# -*- encoding: utf-8 -*-
"""
KERIA
keria.app.delegating module

Testing the Mark II Agent Anchorer
"""

import json
import time
import pytest
from contextlib import closing

from hio.base import doing, tyming
from keri import core, kering
from keri.app import habbing, indirecting
from keri.app.delegating import DelegateRequestHandler
from keri.core import coring, eventing, parsing
from keri.db import dbing

from keria.app import aiding, delegating, notifying, scheduling
from keria.core import longrunning
from keria.end import ending
from keria.app import agenting


@pytest.mark.parametrize(
    "cadence",
    [
        pytest.param(0.0, id="next-cycle"),
        pytest.param(0.125, id="positive-delay"),
    ],
)
def test_anchorer_escrow_cadence(cadence):
    """The doified escrow worker must use its configured cadence on initial and
    recurring yields without changing the Anchorer container's cadence.
    """
    tocks = scheduling.resolveTocks({"anchorerEscrow": cadence}, environ={}).keri
    with habbing.openHby(name="cadence", temp=True, tocks=tocks) as hby:
        parent_tock = 0.25
        anchorer = delegating.Anchorer(hby=hby, tock=parent_tock)
        escrow = anchorer.escrowDoer
        assert escrow in anchorer.doers
        assert escrow.tock == cadence
        dog = escrow(tymth=doing.Doist().tymen(), tock=escrow.tock)
        with closing(dog):
            # Step 1: bind the clock; yield before escrow work.
            assert next(dog) == cadence
            # Step 2: process escrows; yield the same cadence.
            assert next(dog) == cadence
            # The escrow override must not retime the container's other children.
            assert anchorer.tock == parent_tock


def test_sealer():
    with habbing.openHby(name="p1", temp=True) as hby:
        # Create Anchorer to test
        anchorer = delegating.Anchorer(hby=hby)

        # Doer hierarchy
        doist = doing.Doist(tock=0.03125, real=True)
        deeds = doist.enter(doers=[anchorer])

        # Create delegator and delegate Habs
        delegator = hby.makeHab("delegator")
        proxy = hby.makeHab("proxy")
        delegate = hby.makeHab("delegate", delpre=delegator.pre)

        # Try with a bad AID
        with pytest.raises(kering.ValidationError):
            anchorer.delegation(pre="EHgwVwQT15OJvilVvW57HE4w0-GPs_Stj2OFoAHZSysY")

        # Run delegation to escrow inception event
        anchorer.delegation(pre=delegate.pre, proxy=proxy)
        doist.recur(deeds=deeds)

        # The delegate creates another event before its inception is approved
        delegate.interact()
        ixn = delegate.kever.serder

        prefixer = coring.Prefixer(qb64=delegate.pre)
        seqner = coring.Seqner(sn=0)
        assert anchorer.complete(prefixer=prefixer, seqner=seqner) is False

        # Anchor the seal in delegator's KEL, approving the delegation
        seal = eventing.SealEvent(prefixer.qb64, "0", prefixer.qb64)
        delegator.interact(data=[seal._asdict()])
        approval = delegator.kever.serder

        while anchorer.complete(prefixer=prefixer, seqner=seqner) is False:
            doist.recur(deeds=deeds)

        # Will raise with a bad digest
        with pytest.raises(kering.ValidationError):
            # Create saider for the wrong event
            saider = coring.Saider(qb64=delegator.kever.serder.said)
            anchorer.complete(prefixer=prefixer, seqner=seqner, saider=saider)

        assert anchorer.complete(prefixer=prefixer, seqner=seqner) is True

        # The approval's location is stored with the approved inception, not with the
        # delegate's latest event
        anchor = coring.Seqner(sn=approval.sn).qb64b + approval.saidb
        assert bytes(hby.db.getAes(dbing.dgKey(delegate.pre, delegate.pre))) == anchor
        assert hby.db.getAes(dbing.dgKey(delegate.pre, ixn.said)) is None


def test_delegate_request_notification(helpers):
    torname = "delegator"
    teename = "delegatee"

    with (
        habbing.openHby(name="p1", temp=True) as hby,
        helpers.openKeria() as (toragency, toragent, torapp, torclient),
    ):
        anchorer = delegating.Anchorer(hby=hby)

        ending.loadEnds(app=torapp, agency=toragency)
        notifying.loadEnds(app=torapp)
        torapp.add_route("/identifiers", aiding.IdentifierCollectionEnd())

        op = helpers.createAid(torclient, torname, b"0123456789abcdef")
        aid = op["response"]
        torpre = aid["i"]

        fakeproxy = hby.makeHab("proxy")
        teehab = hby.makeHab(teename, delpre=torpre)

        # The delegate-side Anchorer refuses to process delegation until the
        # delegate knows the delegator's KEL.Resolve the delegator agent OOBI
        # into the external delegate HBY so it can process the delegation request
        toroobi = torclient.simulate_get(
            path=f"/oobi/{torpre}/agent/{toragent.agentHab.pre}"
        )
        assert toroobi.status_code == 200
        assert toroobi.headers["Content-Type"] == "application/json+cesr"
        teehab.psr.parse(ims=toroobi.content)

        # The /delegate/request EXN is signed by the proxy sender in this
        # single-sig flow.  The receiving KERIA agent must know that sender's
        # KEL or its Exchanger will escrow/reject the EXN before the handler can
        # create a notification.
        for msg in fakeproxy.db.clonePreIter(pre=fakeproxy.pre):
            parsing.Parser().parse(ims=bytearray(msg), kvy=toragent.kvy, local=True)

        anchorer.delegation(pre=teehab.pre, proxy=fakeproxy)
        # Drive only the escrow branch that emits the outbound messages.  Do
        # not run the Poster's deliver loop here; keeping the queued messages
        # lets this test assert both the request EXN and the raw delegated event.
        anchorer.processPartialWitnessEscrow()

        evts = list(anchorer.postman.evts)
        assert len(evts) == 2

        # First message is the UX-facing KERIpy-compatible request EXN.  This
        # is the new behavior KERIA was missing.
        request = evts[0]
        assert request["src"] == fakeproxy.pre
        assert request["dest"] == torpre
        assert request["topic"] == "delegate"
        assert request["hab"] == fakeproxy
        exn = request["serder"]
        assert exn.ked["r"] == "/delegate/request"
        assert exn.ked["i"] == fakeproxy.pre
        assert exn.ked["a"]["delpre"] == torpre
        assert exn.ked["a"]["aids"] == []

        # Second message is still the raw delegated inception event, preserving
        # the existing delegation protocol path used by the delegator.
        delegated = evts[1]
        assert delegated["src"] == fakeproxy.pre
        assert delegated["dest"] == torpre
        assert delegated["topic"] == "delegate"
        assert delegated["hab"] == fakeproxy
        assert delegated["serder"].ked["t"] == coring.Ilks.dip
        assert delegated["serder"].ked["i"] == teehab.pre

        ims = bytearray(exn.raw) + bytearray(request["attachment"])
        # Parse through the real KERIA agent parser so the registered
        # DelegateRequestHandler, not a direct helper call, creates the
        # notification.
        toragent.parser.parseOne(ims=ims)
        assert toragent.exc.complete(said=exn.said) is True

        res = torclient.simulate_get(path="/notifications")
        assert res.status_code == 200
        notes = res.json
        notifications = [
            note
            for note in notes
            if note["a"].get("r") == DelegateRequestHandler.resource
        ]
        assert len(notifications) == 1

        attrs = notifications[0]["a"]
        assert attrs["src"] == fakeproxy.pre
        assert attrs["r"] == DelegateRequestHandler.resource
        assert attrs["delpre"] == torpre
        assert attrs["aids"] == []

        ked = attrs["ked"]
        assert ked["t"] == coring.Ilks.dip
        assert ked["i"] == teehab.pre
        assert ked["s"] == "0"
        assert ked["d"] == teehab.pre
        assert ked["di"] == torpre


def test_delegator_end(helpers):
    torname = "delegator"
    teename = "delegatee"
    saltb = b"0123456789abcdef"

    with (
        habbing.openHby(name="p1", temp=True) as hby,
        helpers.openKeria() as (toragency, toragent, torapp, torclient),
    ):
        # Create Anchorer to test
        anchorer = delegating.Anchorer(hby=hby)

        escrower = next(
            (doer for doer in toragent.doers if isinstance(doer, agenting.Escrower)),
            None,
        )
        assert escrower is not None
        dipEvtProcDelay = (
            escrower.tock * 60 + 10
        )  # 60 seconds * escrower.tock + 10 seconds

        # setup agency endpoints
        ending.loadEnds(app=torapp, agency=toragency)
        end = aiding.IdentifierCollectionEnd()
        resend = aiding.IdentifierResourceEnd()
        torapp.add_route("/identifiers", end)
        torapp.add_route("/identifiers/{name}", resend)
        torapp.add_route("/identifiers/{name}/events", resend)
        torend = delegating.DelegatorEnd(resend)
        torapp.add_route(delegating.DELEGATION_ROUTE, torend)

        # Create delegator
        salt = b"0123456789abcdef"
        op = helpers.createAid(torclient, torname, salt)
        aid = op["response"]
        torpre = aid["i"]
        assert torpre == "EHgwVwQT15OJvilVvW57HE4w0-GPs_Stj2OFoAHZSysY"

        # setup delegatee
        fakeproxy = hby.makeHab("proxy")
        teehab = hby.makeHab(teename, delpre=torpre)

        # Use valid AID, role and EID
        toroobi = torclient.simulate_get(
            path=f"/oobi/{torpre}/agent/{toragent.agentHab.pre}"
        )
        assert toroobi.status_code == 200
        assert toroobi.headers["Content-Type"] == "application/json+cesr"

        # Try before knowing delegator key state
        with pytest.raises(kering.ValidationError):
            anchorer.delegation(pre=teehab.pre, proxy=fakeproxy)

        # introduce delegator to delegatee
        teehab.psr.parse(ims=toroobi.content)

        # Doer hierarchy
        doist = doing.Doist(tock=0.03125, real=True)
        deeds = doist.enter(doers=([anchorer, toragent]))

        # Run delegation to escrow inception event
        anchorer.delegation(pre=teehab.pre)
        doist.recur(deeds=deeds)

        # normally postman would take care of this but we can do it manually here
        for msg in teehab.db.clonePreIter(pre=teehab.pre):
            parsing.Parser().parse(
                ims=bytearray(msg), kvy=toragent.kvy, local=True
            )  # Local true otherwise it will be a misfit

        # Delegatee hasn't seen delegator anchor
        prefixer = coring.Prefixer(qb64=teehab.pre)
        seqner = coring.Seqner(sn=0)
        assert anchorer.complete(prefixer=prefixer, seqner=seqner) is False

        # Delegator still hasn't processed the delegatee dip event
        doist.recur(deeds=deeds)
        assert teehab.pre not in toragent.agentHab.kevers

        # Anchor the seal in delegator's KEL and approve the escrowed dip event
        seal = dict(i=prefixer.qb64, s="0", d=prefixer.qb64)
        iserder, isigers = helpers.interact(
            pre=aid["i"], bran=saltb, pidx=0, ridx=0, dig=aid["d"], sn="1", data=[seal]
        )
        appDelBody = {"ixn": iserder.ked, "sigs": isigers}
        apprDelRes = torclient.simulate_post(
            path=f"/identifiers/{torname}/delegation", body=json.dumps(appDelBody)
        )
        assert apprDelRes.status_code == 200
        op = apprDelRes.json
        assert op["metadata"]["teepre"] == iserder.ked["a"][0]["i"]

        # Delegator still hasn't processed the delegatee dip event
        assert teehab.pre not in toragent.agentHab.kevers

        # Monitor long running operation indicating escrowed delegatee
        # dip event was successfully processed
        opColEnd = longrunning.OperationCollectionEnd()
        torapp.add_route("/operations", opColEnd)
        opResEnd = longrunning.OperationResourceEnd()
        torapp.add_route("/operations/{name}", opResEnd)
        count = 0
        while not op or "done" not in op or not op["done"]:
            doist.recur(deeds=deeds)
            time.sleep(1)
            res = torclient.simulate_get(path=f"/operations/{op['name']}")
            assert res.status_code == 200
            op = res.json
            count += 1
            if count > dipEvtProcDelay:
                raise Exception("Delegator never processed the delegatee dip event")

        # Delegator escrows completed and now aknowledges the delegatee dip event
        assert teehab.pre in toragent.agentHab.kevers

        # Delegatee hasn't seen the anchor yet
        assert anchorer.complete(prefixer=prefixer, seqner=seqner) is False

        # update delegatee with delegator KEL w/ interaction event
        toroobi = torclient.simulate_get(
            path=f"/oobi/{torpre}/agent/{toragent.agentHab.pre}"
        )
        teehab.psr.parse(ims=toroobi.content)
        count = 0
        while anchorer.complete(prefixer=prefixer, seqner=seqner) is False:
            doist.recur(deeds=deeds)
            if count > 10:
                raise Exception("Delegatee never saw the successful anchor")


def test_anchorer_sends_delegation_chain_to_witnesses(seeder):
    """For each approved delegated event, the Anchorer must send the delegator's KEL to
    the delegatee's witnesses before it marks the delegation complete, including after a
    restart. A witness serves a delegated AID only once it holds that KEL.

    The delegator and delegatee must not share a witness: a shared witness already has
    the delegator's KEL, which hides whether the Anchorer sends it.
    """
    with (
        habbing.openHby(
            name="wan", salt=core.Salter(raw=b"wann-the-witness").qb64, temp=True
        ) as wanHby,
        habbing.openHby(
            name="tor", salt=core.Salter(raw=b"0123456789abcdef").qb64, temp=True
        ) as torHby,
        habbing.openHby(
            name="tee", salt=core.Salter(raw=b"0123456789ghijkl").qb64, temp=True
        ) as teeHby,
    ):
        # wan witnesses tee only; tor has no witnesses
        witnessDoers = indirecting.setupWitness(
            alias="wan", hby=wanHby, tcpPort=5632, httpPort=5642
        )
        wanHab = wanHby.habByName("wan")
        seeder.seedWitEnds(teeHby.db, witHabs=[wanHab], protocols=[kering.Schemes.http])

        # tee is delegated by tor, so tee must know tor's KEL before it incepts
        tor = torHby.makeHab(name="tor")
        parsing.Parser().parse(ims=bytearray(tor.replay()), kvy=teeHby.kvy)
        proxy = teeHby.makeHab(name="proxy")
        tee = teeHby.makeHab(name="tee", wits=[wanHab.pre], toad=1, delpre=tor.pre)

        anchorer = delegating.Anchorer(hby=teeHby)
        doist = doing.Doist(tock=0.03125, doers=witnessDoers + [anchorer])

        def runUntil(done, limit=10.0):
            """Run the witness and the Anchorer until done() or limit seconds pass."""
            tymer = tyming.Tymer(tymth=doist.tymen(), duration=limit)
            while not done() and not tymer.expired:
                doist.recur()
                time.sleep(doist.tock)
            return done()

        def awaitingApproval(serder):
            # tee's event is receipted and sent to tor, waiting for tor's anchor
            return teeHby.db.dune.get(keys=(serder.pre, serder.said)) is not None

        def delegationComplete(sn):
            return (
                teeHby.db.cdel.get(keys=(tee.pre, coring.Seqner(sn=sn).qb64))
                is not None
            )

        def witnessDelegatorSn():
            # The last event of tor's KEL that wan holds, or None if it has none
            kever = wanHby.kevers.get(tor.pre)
            return kever.sn if kever is not None else None

        try:
            doist.enter()

            # Inception: wan receipts tee's dip, which goes to tor for approval
            anchorer.delegation(pre=tee.pre, sn=0, proxy=proxy)
            assert runUntil(lambda: awaitingApproval(tee.kever.serder))
            assert witnessDelegatorSn() is None

            # tor approves the dip by anchoring it, and tee receives the anchor
            tor.interact(data=[{"i": tee.pre, "s": "0", "d": tee.pre}])
            parsing.Parser().parse(
                ims=bytearray(tor.makeOwnEvent(sn=1)), kvy=teeHby.kvy
            )

            # The delegation completes once wan has tor's KEL up to the approval
            assert runUntil(lambda: delegationComplete(0))
            assert witnessDelegatorSn() == 1

            # Rotation: wan's copy of tor's KEL lacks the anchor that will approve it
            tee.rotate()
            drt = tee.kever.serder
            anchorer.delegation(pre=tee.pre, sn=1, proxy=proxy)
            assert runUntil(lambda: awaitingApproval(drt))
            assert not delegationComplete(1)

            # tor approves the drt, and tee receives the anchor
            tor.interact(data=[{"i": tee.pre, "s": drt.snh, "d": drt.said}])
            parsing.Parser().parse(
                ims=bytearray(tor.makeOwnEvent(sn=2)), kvy=teeHby.kvy
            )

            # KERIA restarts after the Anchorer finds the approval but before it sends
            # tor's KEL, so the approved drt is left waiting in the dpub escrow
            anchorer.processUnanchoredEscrow()
            assert teeHby.db.dpub.get(keys=(tee.pre, drt.said)) is not None
            doist.remove([anchorer])
            anchorer = delegating.Anchorer(hby=teeHby)
            doist.extend([anchorer])

            # The new Anchorer sends tor's KEL, now with the drt's approval, and completes
            assert runUntil(lambda: delegationComplete(1))
            assert witnessDelegatorSn() == 2
        finally:
            doist.exit()
