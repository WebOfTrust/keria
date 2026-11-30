# -*- encoding: utf-8 -*-
"""
KERIA
keria.app.basing module

Testing the database classes
"""

import random

import pytest
from keri.app import habbing, signing
from keri.core import coring, parsing, scheming
from keri.peer import exchanging
from keri.vc import proving, protocoling
from keri.vdr import viring

from keria.db import basing

QVI_SAID = "EFgnk_c08WmZGgv9_mpldibRuqFMTQN-rAgtD-TCOwbs"
LE_SAID = "ENTAoj2oNBFpaniRswwPcca9W1ElEeH2V7ahw68HV4G5"


def test_seeker(helpers, seeder, mockHelpingNowUTC):
    salt = b"0123456789abcdef"

    with (
        habbing.openHab(name="hal", salt=salt, temp=True) as (issueeHby, issueeHab),
        habbing.openHab(name="issuer", salt=salt, temp=True) as (issuerHby, issuerHab),
        helpers.withIssuer(name="issuer", hby=issuerHby) as issuer,
    ):
        seeker = basing.Seeker(
            db=issuerHby.db, reger=issuer.rgy.reger, reopen=True, temp=True
        )

        seeder.seedSchema(issueeHby.db)
        seeder.seedSchema(issuerHby.db)

        with pytest.raises(ValueError):
            seeker.generateIndexes(said="INVALIDSCHEMASAID")

        indexes = seeker.generateIndexes(QVI_SAID)

        # Verify the indexes created for the QVI schema
        assert indexes == [
            "5AABAA-s",
            "5AABAA-i",
            "4AABA-ri",
            "5AABAA-i.5AABAA-s",
            "4AAB-a-i",
            "4AAB-a-i.5AABAA-s",
            "4AAB-a-d",
            "5AABAA-s.4AAB-a-d",
            "5AABAA-i.4AAB-a-d",
            "5AABAA-i.5AABAA-s.4AAB-a-d",
            "4AAB-a-i.4AAB-a-d",
            "4AAB-a-i.5AABAA-s.4AAB-a-d",
            "5AABAA-s.4AAB-a-i",
            "5AABAA-i.4AAB-a-i",
            "5AABAA-i.5AABAA-s.4AAB-a-i",
            "4AAB-a-i.4AAB-a-i",
            "4AAB-a-i.5AABAA-s.4AAB-a-i",
            "6AACAAA-a-dt",
            "5AABAA-s.6AACAAA-a-dt",
            "5AABAA-i.6AACAAA-a-dt",
            "5AABAA-i.5AABAA-s.6AACAAA-a-dt",
            "4AAB-a-i.6AACAAA-a-dt",
            "4AAB-a-i.5AABAA-s.6AACAAA-a-dt",
            "5AACAA-a-LEI",
            "5AABAA-s.5AACAA-a-LEI",
            "5AABAA-i.5AACAA-a-LEI",
            "5AABAA-i.5AABAA-s.5AACAA-a-LEI",
            "4AAB-a-i.5AACAA-a-LEI",
            "4AAB-a-i.5AABAA-s.5AACAA-a-LEI",
            "5AAEAA-a-gracePeriod",
            "5AABAA-s.5AAEAA-a-gracePeriod",
            "5AABAA-i.5AAEAA-a-gracePeriod",
            "5AABAA-i.5AABAA-s.5AAEAA-a-gracePeriod",
            "4AAB-a-i.5AAEAA-a-gracePeriod",
            "4AAB-a-i.5AABAA-s.5AAEAA-a-gracePeriod",
        ]

        # Test that the index tables were correctly created
        assert len(seeker.indexes) == 35

        indexes = seeker.generateIndexes(LE_SAID)

        # Test the indexes assigned to the LE schema
        assert indexes == [
            "5AABAA-s",
            "5AABAA-i",
            "4AABA-ri",
            "5AABAA-i.5AABAA-s",
            "4AAB-a-i",
            "4AAB-a-i.5AABAA-s",
            "4AAB-a-d",
            "5AABAA-s.4AAB-a-d",
            "5AABAA-i.4AAB-a-d",
            "5AABAA-i.5AABAA-s.4AAB-a-d",
            "4AAB-a-i.4AAB-a-d",
            "4AAB-a-i.5AABAA-s.4AAB-a-d",
            "5AABAA-s.4AAB-a-i",
            "5AABAA-i.4AAB-a-i",
            "5AABAA-i.5AABAA-s.4AAB-a-i",
            "4AAB-a-i.4AAB-a-i",
            "4AAB-a-i.5AABAA-s.4AAB-a-i",
            "6AACAAA-a-dt",
            "5AABAA-s.6AACAAA-a-dt",
            "5AABAA-i.6AACAAA-a-dt",
            "5AABAA-i.5AABAA-s.6AACAAA-a-dt",
            "4AAB-a-i.6AACAAA-a-dt",
            "4AAB-a-i.5AABAA-s.6AACAAA-a-dt",
            "5AACAA-a-LEI",
            "5AABAA-s.5AACAA-a-LEI",
            "5AABAA-i.5AACAA-a-LEI",
            "5AABAA-i.5AABAA-s.5AACAA-a-LEI",
            "4AAB-a-i.5AACAA-a-LEI",
            "4AAB-a-i.5AABAA-s.5AACAA-a-LEI",
        ]

        # Assure that no new index tables needed to be created
        assert len(seeker.indexes) == 35

        # Test with a bad credential SAID
        with pytest.raises(ValueError):
            seeker.index("EZ-i0d8JZAoTNZH3ULaU6JR2nmwyvYAfSVPzhzS6b5CM")

        # test credential with "oneOf"
        seeker.generateIndexes(said="EBfdlu8R27Fbx-ehrqwImnK-8Cm79sqbAQ4MmvEAYqao")

        issuer.createRegistry(issuerHab.pre, name="issuer")

        for LEI in LEIs:
            qvisaid = issuer.issueQVIvLEI("issuer", issuerHab, issueeHab.pre, LEI)
            seeker.index(qvisaid)

        saids = seeker.find({})
        assert len(list(saids)) == 25

        saids = seeker.find({}).limit(50)
        assert len(list(saids)) == 50

        saids = seeker.find({"-ri": "EACehJRd0wfteUAJgaTTJjMSaQqWvzeeHqAMMqxuqxU4"})
        assert len(list(saids)) == 25

        saids = seeker.find({"-ri": "EAzc9zFLaK22zbrKDGIgKtrpDBNKWKvl8B0FKYAo19z_"})
        assert len(list(saids)) == 0

        saids = seeker.find({"-d": "EAzc9zFLaK22zbrKDGIgKtrpDBNKWKvl8B0FKYAo19z_"})
        assert list(saids) == ["EAzc9zFLaK22zbrKDGIgKtrpDBNKWKvl8B0FKYAo19z_"]

        saids = seeker.find({"-a-LEI": "OKB9487U4IDOG92KVVFN"})
        assert list(saids) == ["EJJzx89f1sTNdOPGHRx3e7ukcFW0F4nq9o7e8taLoNXt"]

        saids = seeker.find({"-a-LEI": {"$eq": "OKB9487U4IDOG92KVVFN"}})
        assert list(saids) == ["EJJzx89f1sTNdOPGHRx3e7ukcFW0F4nq9o7e8taLoNXt"]

        saids = seeker.find({}).sort(["-a-LEI"]).limit(5)
        assert list(saids) == [
            "EAzc9zFLaK22zbrKDGIgKtrpDBNKWKvl8B0FKYAo19z_",
            "EFW50stHOz-0_8Dh7EcYs0DsLZ06d4hwGKjRbOB8hgnR",
            "EBiyZ2iyZodulzaUACzl_Cg6fRc1D0EPyNOooFemFK3e",
            "EIn3igRf049kPQvpLjjLjU80QITreObH4BJguAxMPqis",
            "ENnhxrOOeKIESS7_Yk7yVkJLm6blSOedACZvKFdMcxg5",
        ]

        saids = seeker.find({}).sort(["-a-LEI"]).skip(10).limit(5)
        assert list(saids) == [
            "EDuqEITx0Jx8zZOCdqJU3e-RHvJS0UDZjeeBYPvB-XcK",
            "ELic0LPsg_J9XietLYJ4MrOgSv3v6WqqBscrJMhZOV-V",
            "EJ8_Bzr5vYZkaHmB-MW7VFYdgADg_W8MCZwWG7syjsu3",
            "EPk5vCk-LLOmwityjKBn7HB92w2ViP-vro5_QaK2ueAd",
            "EF7vDsfikOf_rEX2Lc_LFQoQSSxJxUr1Xkxlj9XeMu_l",
        ]

        saids = seeker.find({"-a-LEI": {"$begins": "Q"}}).sort(["-a-LEI"])
        assert list(saids) == [
            "EJCprDNJIkHzDkMm__X1zcz65YBMtaBhjugIPXN0R2iC",
            "EGO5Dh4ADbgDSTj-0X3452s7R6iAjFG2amY1qXlhqVxe",
            "EOMWNhcIYPuXkh-LDZTc--sVL-cOINWNINfqO9kUhnBG",
        ]

        saids = seeker.find(
            {"-i": {"$eq": issuerHab.pre}, "-a-LEI": {"$begins": "Y"}}
        ).sort(["-a-LEI"])
        assert list(saids) == [
            "EA4KV-yecOHV8jt0F2vG7tYRkyikhuOloCXliit_KTHI",
            "EI9K4digb0UgEPi0ZT4Rw1DlSSx5NewLpxl4M-XurJMO",
            "ELAcuTv3lYs7P6N9uP6Ob2oQ10CWhTLpGWJOht5VPvPT",
            "EFl7rgKSxQdEsFomKbeXfSDfGG_9QE0oDzNQ9v8DsJmJ",
        ]

        saids = seeker.find(
            {"-i": {"$eq": issuerHab.pre}, "-a-LEI": {"$eq": "U6452GAE5C4TVRUY9EIX"}}
        ).sort(["-a-LEI"])
        assert list(saids) == ["ELDA-hNidE8nsNOYAg993mOLiYAew_eIgicEiK_ilb9Y"]

        # Try to unindex unknown credential
        with pytest.raises(ValueError):
            seeker.unindex("EZ-i0d8JZAoTNZH3ULaU6JR2nmwyvYAfSVPzhzS6b5CM")

        # Unindex the last one in prep for deletion from DB
        seeker.unindex(qvisaid)

        saids = seeker.find({"-a-LEI": "ZUQA6QTJDNYPF3DLP9NH"})
        assert list(saids) == []

        saids = seeker.find({"-a-LEI": {"$eq": "ZUQA6QTJDNYPF3DLP9NH"}})
        assert list(saids) == []

        saids = seeker.find({}).sort(["-a-LEI"]).skip(45).limit(5)
        assert list(saids) == [
            "EI9K4digb0UgEPi0ZT4Rw1DlSSx5NewLpxl4M-XurJMO",
            "ELAcuTv3lYs7P6N9uP6Ob2oQ10CWhTLpGWJOht5VPvPT",
            "EFl7rgKSxQdEsFomKbeXfSDfGG_9QE0oDzNQ9v8DsJmJ",
            "EOP0GO5JXnEq8BbcRHzUOeokxV45efXzyeDzJsV8_aTn",
        ]

        saids = seeker.find(
            {"-i": {"$eq": issuerHab.pre}, "-a-LEI": {"$begins": "Z"}}
        ).sort(["-a-LEI"])
        assert list(saids) == ["EOP0GO5JXnEq8BbcRHzUOeokxV45efXzyeDzJsV8_aTn"]

        saids = seeker.find(
            {"-i": {"$eq": issuerHab.pre}, "-a-LEI": {"$eq": "ZUQA6QTJDNYPF3DLP9NH"}}
        ).sort(["-a-LEI"])
        assert list(saids) == []


def randomLEI():
    values = "0123456789ABCDEFGHIJKLNMOPQRTUVXZY"
    lei = []
    for _ in range(20):
        lei.append(random.choice(values))

    return "".join(lei)


LEIs = [
    "0TRMLT6GMYU4KR2LF53X",
    "2YYF59AGE86D0414IPXE",
    "4O18CPBR0M98BL0XLKMV",
    "61U5P9O67BU0AJDG09V3",
    "71TPKZZ3BZE76P688I1J",
    "729OF364T863RFDT7U9T",
    "78I9GKEFM361IFY3PIN0",
    "88L360XFZMMQRVOBTOVJ",
    "8BY2XVDFG1KFJN51NHO7",
    "9DTTZO1AZAI3NCR4CDJE",
    "AK0BQ8AMUP83C44V7ROV",
    "ARFTR4V73K611OMR7ERY",
    "CUAJFJD60XF2BGRCXAKG",
    "DIJRO3BFDNCPA69LPEV1",
    "DZZ6D24KM7IM9EPZFV1B",
    "EL55H00R3CZ831I0V9AX",
    "FALI868UXRJ2RMVV3IL1",
    "GIHOVFO3YX15CQ77104O",
    "ICC05EF6YQCT3DNPTM9Y",
    "IP3X8NN44Y95LERBJTV3",
    "IU0QV4FAIVUUDHT76PLQ",
    "JJ2M6KI1UVLR9NMLBQR4",
    "JJFMBB5C56LITKKG0TEJ",
    "K1BC76MZ5JK5G3289MJH",
    "KJJ4LJN00ZHA4VUV8MAO",
    "LEYGGPUNV3LJY3KPFDHP",
    "LRK3QNUZJNJY1VD08MV2",
    "MNUHRN28GQN7VM0G0AKE",
    "N6IBQ8JMQMNOC9RKPR41",
    "NROKZU334DJVEFVZ7G2P",
    "NYCYXM3CRFZJRR6REOAG",
    "O4HPA5M8C3M3791O66VA",
    "OKB9487U4IDOG92KVVFN",
    "OT3VCOMUQUP4BOE2KKG4",
    "OVRCIN9K9I6CGJYHJO2X",
    "P7QQOV1918ONIGJ2XR8R",
    "QA3NXK31GVLM2I6Z93I0",
    "QNA8ZL2DODTF3R87GLX1",
    "QNRDPO6T79ZVRP9C296U",
    "TRM5JMV0G610VJ1102BT",
    "U6452GAE5C4TVRUY9EIX",
    "U6GNXGXNJ1NTV9X7BHO4",
    "U7B3X764DAI54QKIL6NV",
    "V6VXHQ9Y8NB2CGRED7LD",
    "Y0HFPYCR42XB09ODFV07",
    "Y3206FITOG3GRX6QM47Y",
    "YJ6XN9AIRRTR58DZ5I9H",
    "YLBCIFLMZXIDFH96Z66V",
    "ZUCD1UCNH83634ZIM8TC",
    "ZUQA6QTJDNYPF3DLP9NH",
]


def test_exnseeker(helpers, seeder, mockHelpingNowUTC):
    salt = b"0123456789abcdef"

    with (
        habbing.openHab(name="hal", salt=salt, temp=True) as (issueeHby, issueeHab),
        habbing.openHab(name="issuer", salt=salt, temp=True) as (issuerHby, issuerHab),
        helpers.withIssuer(name="issuer", hby=issuerHby) as issuer,
    ):
        seeder.seedSchema(issueeHby.db)
        seeder.seedSchema(issuerHby.db)

        exc = exchanging.Exchanger(hby=issuerHby, handlers=[])

        seeker = basing.ExnSeeker(db=issuerHby.db, reopen=True, temp=True)

        assert list(seeker.indexes.keys()) == [
            "5AABAA-r",
            "5AABAA-r.5AABAA-i",
            "5AABAA-r.4AAB-a-i",
            "5AABAA-r.4AABA-dt",
            "5AABAA-r.6AADAAA-e-acdc-s",
            "5AABAA-i",
            "5AABAA-i.5AABAA-r",
            "5AABAA-i.4AAB-a-i",
            "5AABAA-i.4AABA-dt",
            "5AABAA-i.6AADAAA-e-acdc-s",
            "4AAB-a-i",
            "4AAB-a-i.5AABAA-r",
            "4AAB-a-i.5AABAA-i",
            "4AAB-a-i.4AABA-dt",
            "4AAB-a-i.6AADAAA-e-acdc-s",
            "4AABA-dt",
            "4AABA-dt.5AABAA-r",
            "4AABA-dt.5AABAA-i",
            "4AABA-dt.4AAB-a-i",
            "4AABA-dt.6AADAAA-e-acdc-s",
            "6AADAAA-e-acdc-s",
            "6AADAAA-e-acdc-s.5AABAA-r",
            "6AADAAA-e-acdc-s.5AABAA-i",
            "6AADAAA-e-acdc-s.4AAB-a-i",
            "6AADAAA-e-acdc-s.4AABA-dt",
        ]

        issuer.createRegistry(issuerHab.pre, name="issuer")
        issuer.issueQVIvLEI("issuer", issuerHab, issueeHab.pre, "LEYGGPUNV3LJY3KPFDHP")
        issuer.issueQVIvLEI("issuer", issuerHab, issueeHab.pre, "LRK3QNUZJNJY1VD08MV2")
        qvisaid = issuer.issueQVIvLEI(
            "issuer", issuerHab, issueeHab.pre, "MNUHRN28GQN7VM0G0AKE"
        )

        apply, atc = protocoling.ipexApplyExn(
            issuerHab, issueeHab.pre, "Please give me credential", QVI_SAID, dict()
        )

        msg = bytearray(apply.raw)
        msg.extend(atc)
        parsing.Parser().parseOne(ims=msg, exc=exc)
        seeker.index(apply.said)

        saids = seeker.find({})
        assert list(saids) == [apply.said]

        saids = seeker.find({"-i": {"$eq": issuerHab.pre}})
        assert list(saids) == [apply.said]

        saids = seeker.find({"-a-i": {"$eq": issueeHab.pre}})
        assert list(saids) == [apply.said]

        saids = seeker.find(
            {"-i": {"$eq": issuerHab.pre}, "-a-i": {"$eq": issueeHab.pre}}
        )
        assert list(saids) == [apply.said]

        saids = seeker.find(
            {"-i": {"$eq": issueeHab.pre}, "-a-i": {"$eq": issuerHab.pre}}
        )
        assert list(saids) == []

        msg = signing.serialize(*issuer.rgy.reger.cloneCred(qvisaid))
        iss = issuer.rgy.reger.cloneTvtAt(qvisaid)
        anc = issuerHab.makeOwnEvent(sn=issuerHab.kever.sn)

        grant, atc = protocoling.ipexGrantExn(
            issuerHab,
            message="Here's a credential",
            recp=issueeHab.pre,
            acdc=msg,
            iss=iss,
            anc=anc,
        )

        gmsg = bytearray(grant.raw)
        gmsg.extend(atc)
        parsing.Parser().parseOne(ims=gmsg, exc=exc)
        seeker.index(grant.said)

        saids = seeker.find({"-e-acdc-s": {"$eq": QVI_SAID}})
        assert list(saids) == [grant.said]

        saids = seeker.find({"-i": {"$eq": issuerHab.pre}})
        assert list(saids) == [grant.said, apply.said]

        saids = seeker.find({"-a-i": {"$eq": issueeHab.pre}})
        assert list(saids) == [grant.said, apply.said]


DT = "2026-02-01T00:00:00.000000+00:00"


def makeSchema(props, required):
    sed = {
        "$id": "",
        "$schema": "http://json-schema.org/draft-07/schema#",
        "type": "object",
        "properties": {
            "v": {"type": "string"},
            "d": {"type": "string"},
            "i": {"type": "string"},
            "ri": {"type": "string"},
            "s": {"type": "string"},
            "a": {
                "type": "object",
                "properties": dict(d={"type": "string"}, **props),
                "required": required,
            },
        },
    }
    _, sed = coring.Saider.saidify(sed, label="$id")
    return scheming.Schemer(sed=sed)


@pytest.fixture
def seekerEnv():
    with habbing.openHab(name="seek", salt=b"0123456789abcdef", temp=True) as (
        hby,
        hab,
    ):
        reger = viring.Reger(temp=True)
        seeker = basing.Seeker(db=hby.db, reger=reger, reopen=True, temp=True)

        # skip issuance: Seeker only reads the schema, the saved SAID and the credential
        def save(props, required, data, issuee=True):
            schemer = makeSchema(props, required)
            hby.db.schema.pin(keys=(schemer.said,), val=schemer)
            creder = proving.credential(
                schema=schemer.said,
                issuer=hab.pre,
                data=data,
                recipient=hab.pre if issuee else None,
                status="EBfdlu8R27Fbx-ehrqwImnK-8Cm79sqbAQ4MmvEAYqao",
            )
            reger.creds.put(keys=(creder.said,), val=creder)
            reger.saved.pin(keys=(creder.said,), val=coring.Saider(qb64=creder.said))
            return creder, schemer

        yield hab, seeker, save
        seeker.close(clear=True)
        reger.close(clear=True)


def indexedIn(seeker, said):
    return [
        name
        for name, db in seeker.indexes.items()
        if any(s.qb64 == said for _, s in db.getItemIter())
    ]


def scanned(seeker, filtr, said):
    cursor = seeker.find(filtr)
    return cursor.tableScan([said], cursor.operators)


@pytest.mark.parametrize(
    "kind,value",
    [
        ("number", 21),
        ("number", 0),
        ("number", -7),
        ("integer", 21),
        ("integer", 0),
        ("integer", -7),
        ("boolean", True),
        ("boolean", False),
    ],
)
def test_seeker_non_string_scalars(seekerEnv, kind, value):
    hab, seeker, save = seekerEnv
    creder, _ = save(
        {"i": {"type": "string"}, "x": {"type": kind}, "dt": {"type": "string"}},
        ["i", "x", "dt"],
        dict(i=hab.pre, x=value, dt=DT),
    )
    seeker.index(creder.said)

    filtr = {"-a-x": value}
    assert list(seeker.find({}).sort(["-a-dt"])) == [creder.said]
    assert list(seeker.find(filtr)) == [creder.said]
    assert list(seeker.find({"-s": creder.schema, **filtr})) == [creder.said]
    assert list(seeker.find({"-i": hab.pre, "-s": creder.schema, **filtr})) == [
        creder.said
    ]
    assert scanned(seeker, filtr, creder.said) == [creder.said]

    seeker.unindex(creder.said)
    assert indexedIn(seeker, creder.said) == []


def test_seeker_missing_optional_field(seekerEnv):
    hab, seeker, save = seekerEnv
    creder, _ = save(
        {"i": {"type": "string"}, "x": {"type": "string"}, "dt": {"type": "string"}},
        ["i", "dt"],
        dict(i=hab.pre, dt=DT),
    )
    seeker.index(creder.said)

    xPath = coring.Pather(path=["a", "x"]).qb64
    assert not [name for name in indexedIn(seeker, creder.said) if xPath in name]
    assert indexedIn(seeker, creder.said)
    assert list(seeker.find({"-a-i": hab.pre})) == [creder.said]
    assert list(seeker.find({"-a-x": "v"})) == []

    seeker.unindex(creder.said)
    assert indexedIn(seeker, creder.said) == []


def test_seeker_attestation_without_issuee(seekerEnv):
    hab, seeker, save = seekerEnv
    creder, schemer = save(
        {"dt": {"type": "string"}, "x": {"type": "string"}},
        ["dt", "x"],
        dict(dt=DT, x="v"),
        issuee=False,
    )
    seeker.index(creder.said)

    issuee = basing.ISSUEE_FIELD.qb64
    assert not [name for name in seeker.generateIndexes(schemer.said) if issuee in name]
    assert not [name for name in indexedIn(seeker, creder.said) if issuee in name]
    assert list(seeker.find({"-a-x": "v"})) == [creder.said]
    assert list(seeker.find({"-i": hab.pre, "-a-x": "v"})) == [creder.said]

    seeker.unindex(creder.said)
    assert indexedIn(seeker, creder.said) == []


@pytest.mark.parametrize(
    "kind,stored,queried",
    [
        ("boolean", True, 1),
        ("boolean", False, 0),
        ("integer", 1, True),
        ("integer", 0, False),
    ],
)
def test_seeker_booleans_and_numbers_never_match(seekerEnv, kind, stored, queried):
    hab, seeker, save = seekerEnv
    creder, _ = save(
        {"i": {"type": "string"}, "x": {"type": kind}},
        ["i", "x"],
        dict(i=hab.pre, x=stored),
    )
    seeker.index(creder.said)

    filtr = {"-a-x": queried}
    assert list(seeker.find(filtr)) == []
    assert scanned(seeker, filtr, creder.said) == []


@pytest.mark.parametrize("stored,queried", [(21.0, 21), (21, 21.0)])
def test_seeker_integral_float_matches_int(seekerEnv, stored, queried):
    hab, seeker, save = seekerEnv
    creder, _ = save(
        {"i": {"type": "string"}, "x": {"type": "number"}},
        ["i", "x"],
        dict(i=hab.pre, x=stored),
    )
    seeker.index(creder.said)

    filtr = {"-a-x": queried}
    assert list(seeker.find(filtr)) == [creder.said]
    assert scanned(seeker, filtr, creder.said) == [creder.said]


def test_seeker_fractional_number(seekerEnv):
    hab, seeker, save = seekerEnv
    creder, _ = save(
        {"i": {"type": "string"}, "x": {"type": "number"}},
        ["i", "x"],
        dict(i=hab.pre, x=21.5),
    )
    seeker.index(creder.said)

    filtr = {"-a-x": 21.5}
    assert list(seeker.find(filtr)) == [creder.said]
    assert scanned(seeker, filtr, creder.said) == [creder.said]
