# APRS group messages: design

**Intent:** Show APRS messages sent to everyone (CQ, QST, bulletins) in the
APRS Messages window alongside direct ones, with the addressee on each line.

**Rules**
- Show messages to our callsign, exactly `CQ` or `QST`, or starting with `BLN`.
- ACK only messages addressed to our own callsign.
- Received lines read `[time] From X To Y [num]: text`; `[num]` is omitted when
  there is no message number.
- Group messages use a new `aprs_group` color (light magenta).
- A group message is shown once per sender, addressee and text. An identical
  bulletin sent later stays hidden until restart or the remembered set resets.

**Non-goals:** Sending is unchanged. Messages arriving before the window is
first opened are still discarded (existing behavior).

**Approaches:** Extend the existing addressee filter in
`AprsScreen.receive_unproto_text` (chosen: every message already arrives there).
A separate bulletin window, or a configurable group list, adds UI and settings
that were not requested.

**Also:** tests and user guide update.
