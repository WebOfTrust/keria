"""
Configure PyTest

Use this module to configure pytest
https://docs.pytest.org/en/latest/pythonpath.html

"""

import errno

import pytest

from hio.core.tcp import clienting
from keri.core import coring
from keri.help import helping
from keria.testing import testing_helper


@pytest.fixture
def helpers():
    return testing_helper.Helpers


@pytest.fixture
def seeder():
    return testing_helper.DbSeed


@pytest.fixture()
def mockHelpingNowUTC(monkeypatch):
    """
    Replace nowUTC universally with fixed value for testing
    """
    monkeypatch.setattr(helping, "nowUTC", testing_helper.Helpers.mockNowUTC)


@pytest.fixture()
def mockHelpingNowIso8601(monkeypatch):
    """
    Replace nowIso8601 universally with fixed value for testing
    """
    monkeypatch.setattr(helping, "nowIso8601", testing_helper.Helpers.mockNowIso8601)


@pytest.fixture()
def mockCoringRandomNonce(monkeypatch):
    """Replay randomNonce with fixed falue for testing"""
    monkeypatch.setattr(coring, "randomNonce", testing_helper.Helpers.mockRandomNonce)


def acceptToleratingRefusedConnect(accept):
    """
    macOS 15 and the macOS 26 builds on GitHub runners report a refused non-blocking loopback
    connect as EISCONN on the second connect(), and hio's Client.accept then raises EINVAL from
    getpeername instead of trying again. Our tests connect to witnesses and agents before they
    listen, so apply the fix proposed upstream in https://github.com/ioflo/hio/pull/202 (issue
    #203): a socket that is not connected yet is kept, a shut-down one is reopened, and either
    way the connection loop retries.
    TODO: remove once the hio pin includes that fix (backport: GLEIF-IT/hio #39).
    """

    def wrapped(self):
        try:
            return accept(self)
        except OSError as ex:
            if ex.errno == errno.ENOTCONN:
                return False
            if ex.errno == errno.EINVAL:
                self.reopen()
                return False
            raise

    return wrapped


clienting.Client.accept = acceptToleratingRefusedConnect(clienting.Client.accept)
