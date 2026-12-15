"""Delegated identifier request and approval support.

Delegation has two separate protocol surfaces that are easy to conflate:

* The delegatee sends a ``/delegate/request`` EXN to the delegator so user
  agents can surface a reviewable request. This EXN embeds the delegated
  inception or rotation event and is only a notification/discovery surface.
* The delegator approves manually by anchoring the delegate event seal in a
  delegator interaction event via ``/identifiers/{name}/delegation``.

The request EXN is signed by the sender habitat selected by ``Anchorer``. For
Signify agents that is usually the delegatee's agent/proxy AID, not the new
delegated AID itself. Therefore the delegator must already know enough of that
sender's KEL, normally by resolving a delegate-side OOBI, before its exchanger
can validate the EXN and convert it into a notification.
"""

import falcon

from hio.base import doing
from keri import kering, help
from keri.app import forwarding, agenting, habbing, delegating
from keri.core import coring, serdering
from keri.db import dbing
from keria.core import httping, longrunning
from keria.app import scheduling

DELEGATION_ROUTE = "/identifiers/{name}/delegation"

logger = help.ogler.getLogger()


def loadEnds(app, identifierResource):
    gatorEnd = DelegatorEnd(identifierResource)
    app.add_route(DELEGATION_ROUTE, gatorEnd)


class Anchorer(doing.DoDoer):
    """
    Sends messages to Delegator of an identifier and wait for the anchoring event to
    be processed to ensure the inception or rotation event has been approved by the delegator.

    Removes all Doers and exits as Done once the event has been anchored.

    """

    def __init__(self, hby, proxy=None, **kwa):
        """
        For the current event, gather the current set of witnesses, send the event,
        gather all receipts and send them to all other witnesses

        Parameters:
            hby (Habery): Habery of the agent to populate witnesses
            proxy (Hab): Agent Hab to use as a messaging proxy to send messages to the delegator on behalf of SignifyHab instances as SignifyHabs cannot sign messages in a KERIA Agent.
        """
        self.hby = hby
        self.postman = forwarding.Poster(hby=hby)
        self.witq = agenting.WitnessInquisitor(hby=hby)
        self.witDoer = agenting.Receiptor(hby=self.hby)
        self.escrowDoer = doing.doify(self.escrowDo, tock=hby.tocks["anchorerEscrow"])
        self.proxy = proxy
        # Open messengers to witnesses by (delegatee prefix, event SAID), then by
        # witness. Only the dpub escrow is durable: after a restart, an entry without
        # messengers is sent again.
        self.messengers = dict()

        super(Anchorer, self).__init__(
            doers=[
                self.witq,
                self.witDoer,
                self.postman,
                self.escrowDoer,
            ],
            **kwa,
        )

    def delegation(self, pre, sn=None, proxy=None):
        if pre not in self.hby.habs:
            raise kering.ValidationError(
                f"{pre} is not a valid local AID for delegation"
            )

        if proxy is not None:
            self.proxy = proxy

        # load the hab of the delegated identifier to anchor
        hab = self.hby.habs[pre]
        delpre = hab.kever.delpre  # get the delegator identifier
        if delpre not in hab.kevers:
            raise kering.ValidationError(
                f"delegator {delpre} not found, unable to process delegation"
            )

        sn = sn if sn is not None else hab.kever.sner.num

        # load the event and signatures
        evt = hab.makeOwnEvent(sn=sn)

        srdr = serdering.SerderKERI(raw=evt)
        self.witDoer.msgs.append(dict(pre=pre, sn=srdr.sn))
        self.hby.db.dpwe.pin(keys=(srdr.pre, srdr.said), val=srdr)

    def complete(self, prefixer, seqner, saider=None):
        """Check for completed delegation protocol for the specific event

        Parameters:
            prefixer (Prefixer): qb64 identifier prefix of event to check
            seqner (Seqner): sequence number of event to check
            saider (Saider): optional digest of event to verify

        Returns:

        """
        csaider = self.hby.db.cdel.get(keys=(prefixer.qb64, seqner.qb64))
        if not csaider:
            return False
        else:
            if saider and (csaider.qb64 != saider.qb64):
                raise kering.ValidationError(
                    f"invalid delegation protocol escrowed event {csaider.qb64}-{saider.qb64}"
                )

        return True

    def escrowDo(self, tymth, tock=scheduling.DEFAULT_TOCK, temp=False, **opts):
        """Process escrows of group multisig identifiers waiting to be compeleted.

        Steps involve:
           1. Sending local event with sig to other participants
           2. Waiting for signature threshold to be met.
           3. If elected and delegated identifier, send complete event to delegator
           4. If delegated, wait for delegator's anchored seal
           5. If elected, send event to witnesses and collect receipts.
           6. Otherwise, wait for fully receipted event

        Parameters:
            tymth (function): injected function wrapper closure returned by .tymen() of
                Tymist instance. Calling tymth() returns associated Tymist .tyme.
            tock (float): injected cadence from the Habery anchoring configuration

        """
        # enter context
        self.wind(tymth)
        _ = yield tock

        while True:
            self.processEscrows()
            yield tock

    def processEscrows(self):
        self.processPartialWitnessEscrow()
        self.processUnanchoredEscrow()
        self.processWitnessPublication()

    def processUnanchoredEscrow(self):
        """
        Process escrow of unacnchored events that have been delegated and are waiting for delegator anchor/approval.
        """
        for (
            pre,
            said,
        ), serder in self.hby.db.dune.getItemIter():  # group partial witness escrow
            kever = self.hby.kevers[pre]
            dkever = self.hby.kevers[kever.delpre]

            seal = dict(i=serder.pre, s=serder.snh, d=serder.said)
            if dserder := self.hby.db.findAnchoringSealEvent(
                dkever.prefixer.qb64, seal=seal
            ):
                seqner = coring.Seqner(sn=dserder.sn)
                couple = seqner.qb64b + dserder.saidb
                dgkey = dbing.dgKey(serder.preb, serder.saidb)
                self.hby.db.setAes(
                    dgkey, couple
                )  # authorizer event seal (delegator/issuer)

                # Move to escrow waiting for the witnesses to get the delegator's KEL
                logger.info(
                    "[%s]: Delegation approval received, %s confirmed", pre, serder.pre
                )
                self.hby.db.dpub.put(keys=(pre, said), val=serder)
                self.hby.db.dune.rem(keys=(pre, said))

    def processWitnessPublication(self):
        """
        Process escrow of approved delegated events whose witnesses must still be sent the
        delegation chain. A witness does not serve a delegated identifier until it holds the
        delegator's KEL, and a verifier cannot accept the delegated event until that KEL
        includes the approving anchor, so publication follows approval and precedes completion.
        """
        for (pre, said), serder in self.hby.db.dpub.getItemIter():
            hab = self.hby.habs[pre]
            messengers = self.messengers.setdefault((pre, said), dict())
            unsent = [wit for wit in hab.kever.wits if wit not in messengers]
            if unsent:
                kel = bytearray()
                for msg in self.hby.db.cloneDelegation(hab.kever):
                    kel.extend(msg)
                for wit in unsent:
                    try:
                        messenger = agenting.messenger(hab, wit)
                    except (kering.ConfigurationError, OSError) as ex:
                        # Unresolvable witness: leave it unsent and try again next pass
                        logger.error(
                            "[%s]: cannot reach witness %s to send delegator KEL: %s",
                            pre,
                            wit,
                            ex,
                        )
                        continue
                    messenger.msgs.append(bytearray(kel))
                    messengers[wit] = messenger
                    self.extend([messenger])

            if len(messengers) < len(hab.kever.wits) or not all(
                messenger.idle for messenger in messengers.values()
            ):
                continue

            self.remove(list(messengers.values()))
            del self.messengers[(pre, said)]
            logger.info("[%s]: Delegator KEL sent to witnesses of %s", pre, said)
            self.hby.db.cdel.put(
                keys=(pre, coring.Seqner(sn=serder.sn).qb64),
                val=coring.Saider(qb64=serder.said),
            )
            self.hby.db.dpub.rem(keys=(pre, said))

    def processPartialWitnessEscrow(self):
        """
        Process escrow of delegated events that do not have a full compliment of receipts
        from witnesses yet.  When receipting is complete, remove from escrow and cue up a message
        that the event is complete.

        """
        for (
            pre,
            said,
        ), serder in self.hby.db.dpwe.getItemIter():  # group partial witness escrow
            hab = self.hby.habs[pre]
            kever = self.hby.kevers[pre]
            delpre = hab.kever.delpre  # get the delegator identifier
            dgkey = dbing.dgKey(pre, serder.said)
            seqner = coring.Seqner(sn=serder.sn)

            # Load all the witness receipts we have so far
            wigs = self.hby.db.getWigs(dgkey)
            if len(wigs) == len(
                kever.wits
            ):  # We have all of them, this event is finished
                if len(kever.wits) > 0:
                    witnessed = False
                    for cue in self.witDoer.cues:
                        if cue["pre"] == serder.pre and cue["sn"] == seqner.sn:
                            witnessed = True
                    if not witnessed:
                        continue
                logger.info(
                    "[%s]: Witness receipts complete, waiting for delegation approval for %s",
                    pre,
                    serder.pre,
                )
                smids = []
                if isinstance(hab, habbing.GroupHab):
                    phab = hab.mhab
                    smids = hab.smids
                elif self.proxy is not None:
                    phab = self.proxy
                elif hab.kever.sn > 0:
                    phab = hab
                else:
                    raise kering.ValidationError(
                        "No proxy to send messages for delegation for AID %s]", pre
                    )

                evt = hab.db.cloneEvtMsg(pre=serder.pre, fn=0, dig=serder.said)

                srdr = serdering.SerderKERI(raw=evt)
                # Send the UX-facing request EXN before the raw delegated event.
                # The EXN sender is phab, so the delegator must already know
                # phab's KEL or the exchanger will reject the request as coming
                # from an unknown sender.
                exn, atc = delegating.delegateRequestExn(
                    phab, delpre=delpre, evt=bytes(evt), aids=smids
                )
                self.postman.send(
                    hab=phab,
                    dest=delpre,
                    topic="delegate",
                    serder=exn,
                    attachment=atc,
                )
                del evt[: srdr.size]
                self.postman.send(
                    hab=phab, dest=delpre, topic="delegate", serder=srdr, attachment=evt
                )

                self.hby.db.dpwe.rem(keys=(pre, said))
                self.hby.db.dune.pin(keys=(srdr.pre, srdr.said), val=srdr)


class DelegatorEnd:
    """Resource class for handling delegator events"""

    def __init__(self, identifierResource) -> None:
        """

        Parameters:
            identifierResource (IdentifierResourceEnd): endpoint class for creating rotation and interaction events

        """
        self.identifierResource = identifierResource

    def on_post(self, req, rep, name):
        """Identifier delegator endpoint POST to create the ixn anchor and approve the delegation

        Parameters:
            req (Request): falcon.Request HTTP request object
            rep (Response): falcon.Response HTTP response object
            name (str): human readable name or prefix for Hab to rename

        responses:
            200:
                description: Delegation approved and interaction event created.
                content:
                  application/json:
                    schema:
                      - $ref: '#/components/schemas/DelegatorOperation'
            400:
                description: Bad request. This could be due to missing or invalid parameters.
            404:
                description: Not found. The specified identifier does not exist.

        """
        if not name:
            raise falcon.HTTPBadRequest(description="name is required")
        agent = req.context.agent
        hab = (
            agent.hby.habs[name]
            if name in agent.hby.habs
            else agent.hby.habByName(name)
        )

        if hab is None:
            raise falcon.HTTPNotFound(title=f"No AID with name or prefix {name} found")

        body = req.get_media()
        anc = httping.getRequiredParam(body, "ixn")

        if not agent.hby.db.findAnchoringSealEvent(hab.pre, seal=anc):
            op = self.identifierResource.interact(agent, name, body)

        # successful approval returns the delegatee prefix
        teepre = approveDelegation(hab, anc)
        adop = agent.monitor.submit(
            anc["d"],
            longrunning.OpTypes.delegation,
            metadata=dict(
                pre=hab.kever.prefixer.qb64, teepre=teepre, anchor=anc, depends=op
            ),
        )

        try:
            rep.status = falcon.HTTP_200
            rep.content_type = "application/json"
            rep.data = adop.to_json().encode("utf-8")
            return rep
        except (kering.AuthError, ValueError) as e:
            raise falcon.HTTPBadRequest(description=e.args[0])


def approveDelegation(hab, anc) -> str:
    serder = serdering.SerderKERI(sad=anc)

    teepre = anc["a"][0]["i"]
    teesaid = anc["a"][0]["d"]

    for (pre, sn), dig in hab.db.delegables.getItemIter():
        if pre == teepre:
            seqner = coring.Seqner(sn=serder.sn)
            couple = seqner.qb64b + serder.saidb
            dgkey = dbing.dgKey(
                coring.Saider(qb64=teepre).qb64b, coring.Saider(qb64=teesaid).qb64b
            )
            # The dip event should have been received from the delegatee via an HTTP call and be in
            # the delegator escrows (hence the hab.db.delegables above).
            # Adding the authorize event seal allows the dip to be processed and added to the
            # delegator kever
            hab.db.setAes(dgkey, couple)  # authorizer event seal (delegator/issuer)

    return teepre
