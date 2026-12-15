# =============================================================================
# Tests for AprsScreen inbound message filtering and display.
# =============================================================================

import importlib.util
import pathlib
import sys
import types
from unittest.mock import MagicMock

import pytest


def _urwid_stub():
    mod = types.ModuleType('urwid')
    mod.ListBox = object
    mod.WidgetWrap = object
    mod.__getattr__ = lambda name: MagicMock()
    return mod


_STUBS = {
    'urwid': _urwid_stub(),
    'ax25': MagicMock(),
    'ax25.netrom': MagicMock(),
    'config': MagicMock(),
    'pserver': MagicMock(),
    'urwidx': MagicMock(),
}

for _name, _stub in _STUBS.items():
    sys.modules.pop(_name, None)
    sys.modules[_name] = _stub

_PARACON_FILE = pathlib.Path(__file__).parent.parent / 'paracon' / 'paracon.py'
_spec = importlib.util.spec_from_file_location('_paracon_aprs', _PARACON_FILE)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

MY_CALL = 'K6XYZ'


@pytest.fixture
def screen(monkeypatch):
    values = {('AprsMessages', 'source'): MY_CALL}
    cfg = MagicMock()
    cfg.get.side_effect = lambda s, k: values.get((s, k))
    monkeypatch.setattr(_mod, 'config', cfg)
    monkeypatch.setattr(_mod, 'app', MagicMock(), raising=False)
    scr = _mod.AprsScreen.__new__(_mod.AprsScreen)
    scr._seen_msg_ids = set()
    scr._seen_acks = set()
    scr._seen_group_msgs = set()
    scr._list = MagicMock(size=(80, 20))
    scr.lines = []
    scr.acks = []
    scr.add_line = scr.lines.append
    scr._send_ack = lambda to, num: scr.acks.append((to, num))
    return scr


def _msg(to, body):
    return ':{:<9}:{}'.format(to, body)


def _shown(scr):
    """Displayed (attribute, text) pairs, without the timestamps."""
    return [(attr, text.split('] ', 1)[1]) for attr, text in scr.lines]


def test_direct_message_shown_and_acked(screen):
    screen.receive_unproto_text('W6ABC', _msg(MY_CALL, 'hi{12'))
    assert _shown(screen) == [
        ('aprs_inbound', 'From W6ABC To K6XYZ [12]: hi')]
    assert screen.acks == [('W6ABC', '12')]


@pytest.mark.parametrize('to', ['CQ', 'QST', 'BLN', 'BLN1', 'BLNA', 'BLN1WX'])
def test_group_message_shown_but_never_acked(screen, to):
    screen.receive_unproto_text('W6ABC', _msg(to, 'hello{3'))
    assert _shown(screen) == [
        ('aprs_group', 'From W6ABC To {} [3]: hello'.format(to))]
    assert screen.acks == []


def test_number_omitted_when_absent(screen):
    screen.receive_unproto_text('W6ABC', _msg('BLN1', 'Net tonight'))
    assert _shown(screen) == [
        ('aprs_group', 'From W6ABC To BLN1: Net tonight')]


@pytest.mark.parametrize('to', ['N6DEF', 'CQDX', 'QSTX', 'K6XYZ-1'])
def test_other_addressees_ignored(screen, to):
    screen.receive_unproto_text('W6ABC', _msg(to, 'hello{3'))
    assert screen.lines == []
    assert screen.acks == []


def test_repeated_group_message_shown_once(screen):
    for call, to, body in [
            ('W6ABC', 'BLN1', 'one'), ('W6ABC', 'BLN1', 'one'),
            ('W6ABC', 'BLN1', 'two'), ('W6ABC', 'BLN2', 'one'),
            ('N6DEF', 'BLN1', 'one')]:
        screen.receive_unproto_text(call, _msg(to, body))
    assert len(screen.lines) == 4


def test_group_number_does_not_hide_direct_message(screen):
    screen.receive_unproto_text('W6ABC', _msg('CQ', 'hello{3'))
    screen.receive_unproto_text('W6ABC', _msg(MY_CALL, 'hi{3'))
    assert len(screen.lines) == 2
    assert screen.acks == [('W6ABC', '3')]


def test_third_party_bulletin_shows_originator(screen):
    screen.receive_unproto_text(
        'IGATE', '}W6ABC>APRS,TCPIP,IGATE*:' + _msg('BLN1', 'Net'))
    assert _shown(screen) == [('aprs_group', 'From W6ABC To BLN1: Net')]


def test_malformed_third_party_header_ignored(screen):
    screen.receive_unproto_text('IGATE', '}junk:' + _msg('BLN1', 'Net'))
    assert screen.lines == []


def test_echo_of_own_group_message_ignored(screen):
    screen.receive_unproto_text(MY_CALL, _msg('CQ', 'hello{3'))
    assert screen.lines == []


def test_bulletin_missed_before_window_opened_is_shown_on_repeat(screen):
    screen._list.size = None
    screen.receive_unproto_text('W6ABC', _msg('BLN1', 'Net'))
    screen.lines.clear()
    screen._list.size = (80, 20)
    screen.receive_unproto_text('W6ABC', _msg('BLN1', 'Net'))
    assert len(screen.lines) == 1
