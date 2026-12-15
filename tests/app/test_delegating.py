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
from types import SimpleNamespace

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

        prefixer = coring.Prefixer(qb64=delegate.pre)
        seqner = coring.Seqner(sn=0)
        assert anchorer.complete(prefixer=prefixer, seqner=seqner) is False

        # Anchor the seal in delegator's KEL, approving the delegation
        seal = eventing.SealEvent(prefixer.qb64, "0", prefixer.qb64)
        delegator.interact(data=[seal._asdict()])

        while anchorer.complete(prefixer=prefixer, seqner=seqner) is False:
            doist.recur(deeds=deeds)

        # Will raise with a bad digest
        with pytest.raises(kering.ValidationError):
            # Create saider for the wrong event
            saider = coring.Saider(qb64=delegator.kever.serder.said)
            anchorer.complete(prefixer=prefixer, seqner=seqner, saider=saider)

        assert anchorer.complete(prefixer=prefixer, seqner=seqner) is True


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


def _replay(src, pre, dst):
    """Parse the KEL of pre held by src into dst, as a remote party would."""
    kvy = eventing.Kevery(db=dst.db, lax=True, local=False)
    for msg in src.db.clonePreIter(pre=pre):
        parsing.Parser().parse(ims=bytearray(msg), kvy=kvy)
    kvy.processEscrows()


@pytest.fixture
def delegation(seeder):
    """A delegated AID, awaiting approval, whose only witness is unknown to its delegator.

    The delegator and delegatee must not share a witness: a shared witness already holds the
    delegator's KEL and hides whether the delegatee's agent sends it.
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
        witDoers = indirecting.setupWitness(
            alias="wan", hby=wanHby, tcpPort=5632, httpPort=5642
        )
        wanHab = wanHby.habByName("wan")
        seeder.seedWitEnds(teeHby.db, witHabs=[wanHab], protocols=[kering.Schemes.http])

        tor = torHby.makeHab(name="tor")
        _replay(torHby, tor.pre, teeHby)
        proxy = teeHby.makeHab(name="proxy")
        tee = teeHby.makeHab(name="tee", wits=[wanHab.pre], toad=1, delpre=tor.pre)

        anchorer = delegating.Anchorer(hby=teeHby)
        doist = doing.Doist(limit=0.0, tock=0.03125, doers=witDoers + [anchorer])
        doist.enter()

        def run(until, limit=10.0):
            tymer = tyming.Tymer(tymth=doist.tymen(), duration=limit)
            while not until() and not tymer.expired:
                doist.recur()
                time.sleep(doist.tock)
            return until()

        def approve(serder):
            tor.interact(data=[dict(i=serder.pre, s=serder.snh, d=serder.said)])
            _replay(torHby, tor.pre, teeHby)

        def complete(sn):
            return anchorer.complete(tee.kever.prefixer, coring.Seqner(sn=sn))

        anchorer.delegation(pre=tee.pre, sn=0, proxy=proxy)
        assert run(lambda: teeHby.db.dune.get(keys=(tee.pre, tee.pre)) is not None)
        try:
            yield SimpleNamespace(
                anchorer=anchorer,
                doist=doist,
                tor=tor,
                tee=tee,
                teeHby=teeHby,
                wanHby=wanHby,
                proxy=proxy,
                run=run,
                approve=approve,
                complete=complete,
            )
        finally:
            doist.exit()


def test_anchorer_sends_delegation_chain_to_witnesses(delegation):
    """Each approved establishment event must leave the delegatee's witnesses holding the
    delegator's KEL up to the approving event before the delegation completes."""
    d = delegation
    assert d.tor.pre not in d.wanHby.kevers

    d.approve(d.tee.kever.serder)
    assert d.run(lambda: d.complete(0))
    assert d.wanHby.kevers[d.tor.pre].sn == 1

    # The witness's copy is now stale with respect to the approval of a rotation
    d.tee.rotate()
    d.anchorer.delegation(pre=d.tee.pre, sn=1, proxy=d.proxy)
    said = d.tee.kever.serder.said
    assert d.run(lambda: d.teeHby.db.dune.get(keys=(d.tee.pre, said)) is not None)
    assert not d.complete(1)
    assert d.wanHby.kevers[d.tor.pre].sn == 1

    d.approve(d.tee.kever.serder)
    assert d.run(lambda: d.complete(1))
    assert d.wanHby.kevers[d.tor.pre].sn == 2


def test_anchorer_resumes_publication_after_restart(delegation):
    """An approved event still waiting on publication is sent by a new Anchorer."""
    d = delegation
    d.approve(d.tee.kever.serder)
    d.anchorer.processUnanchoredEscrow()
    assert d.teeHby.db.dpub.get(keys=(d.tee.pre, d.tee.pre)) is not None
    assert not d.complete(0)

    d.doist.remove([d.anchorer])
    restarted = delegating.Anchorer(hby=d.teeHby)
    d.doist.extend([restarted])

    assert d.run(lambda: d.complete(0))
    assert d.tor.pre in d.wanHby.kevers


def test_anchorer_seals_approved_event():
    """The approval seal belongs to the approved event, not to the latest event."""
    with habbing.openHby(name="seal", temp=True) as hby:
        anchorer = delegating.Anchorer(hby=hby)
        delegator = hby.makeHab("delegator")
        proxy = hby.makeHab("proxy")
        delegate = hby.makeHab("delegate", delpre=delegator.pre)
        anchorer.delegation(pre=delegate.pre, proxy=proxy)
        anchorer.processPartialWitnessEscrow()

        # The AID moves on before its approval is found
        delegate.interact()
        latest = delegate.kever.serder.said
        delegator.interact(data=[dict(i=delegate.pre, s="0", d=delegate.pre)])
        anchorer.processUnanchoredEscrow()

        couple = coring.Seqner(sn=1).qb64b + delegator.kever.serder.saidb
        assert bytes(hby.db.getAes(dbing.dgKey(delegate.pre, delegate.pre))) == couple
        assert hby.db.getAes(dbing.dgKey(delegate.pre, latest)) is None
