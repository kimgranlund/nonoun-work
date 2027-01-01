"""Cases of messages.py selftest, kept in command output order across subjects."""
import os
import shutil
import tempfile
from .fixtures import Harness, SelftestFail
from .transitions import (case_create, case_follow_up, case_new_expired, case_new_to_read, case_read_expired,
                          case_read_to_done)
from .refusals import (case_ack_no_reply, case_ack_unread, case_backward, case_bad_follow_up, case_bad_protocol,
                       case_caller_stamps, case_invalid_names, case_list_skips_unknown, case_malformed,
                       case_missing_fields, case_non_recipient, case_size_cap)
from .concurrency import case_race, case_race_control, case_worktree
from .entries import (case_entry_forms, case_entry_forms_control, case_entry_forms_typed, case_entry_parses,
                      case_entry_refreshed, case_entry_refused, case_entry_root_forms, case_entry_scripted,
                      case_entry_scripted_no_reply, case_entry_written, case_expire_declared_late)
from .waiting import (case_backlog, case_wait_claim_control, case_wait_no_body, case_wait_present,
                      case_wait_refused, case_wait_skips, case_wait_timeout, case_wait_wakes)
from .registry import (case_default_sender, case_default_sender_registered, case_handshake,
                       case_receivers_and_orphans, case_registry_refuses_unknown, case_registry_warns_reader_less)
from .messenger import case_messenger_delivery
from .lifecycle import (case_activation_report, case_beat_keeps_window, case_entry_survives_update,
                        case_lease_handoff, case_lease_liveness, case_round_trip, case_watch_command,
                        case_watch_lapse)
from .findings import case_findings
from .forms import (case_form_broken, case_form_help, case_form_prints, case_form_reference, case_form_whole,
                    case_thread_answers, case_thread_approval, case_thread_broken, case_thread_edited,
                    case_thread_input, case_thread_late, case_thread_taken, case_thread_whole)


SELFTEST_CASES = (
    ('create', case_create),
    ('new to read', case_new_to_read),
    ('read to done, follow-up false', case_read_to_done),
    ('read to done, follow-up true after a reply', case_follow_up),
    ('new to done, expired', case_new_expired),
    ('read to done, expired, no reply, notice sent', case_read_expired),
    ('refused: ack of an unread message', case_ack_unread),
    ('refused: read by a non-recipient', case_non_recipient),
    ('refused: backward moves', case_backward),
    ('refused: ack with follow-up and no reply', case_ack_no_reply),
    ('refused: caller-set stamps', case_caller_stamps),
    ('refused: missing required fields', case_missing_fields),
    ('refused: protocol value not the mailbox AGENTS.md or CONTEXT.md', case_bad_protocol),
    ('refused: follow_up_requested not true or false', case_bad_follow_up),
    ('refused: malformed file in every subcommand', case_malformed),
    ('list: skips an unreadable message and names it on stderr', case_list_skips_unknown),
    ('refused: size cap', case_size_cap),
    ('refused: invalid names and ids', case_invalid_names),
    ('race: one winner', case_race),
    ('race: non-atomic claim detected', case_race_control),
    ('worktree: one shared mailbox', case_worktree),
    ('entry files: written by send', case_entry_written),
    ('entry files: refreshed by the next send', case_entry_refreshed),
    ('entry files: same bytes for a relative and an absolute --root', case_entry_root_forms),
    ('entry files: refused send writes none', case_entry_refused),
    ('entry files: every command parses', case_entry_parses),
    ('entry files: scripted path-only run', case_entry_scripted),
    ('entry files: scripted run without the reply is refused', case_entry_scripted_no_reply),
    ('entry files: a declared repo moves to CONTEXT.md with a forwarder; old messages untouched', case_entry_forms),
    ('control: a copy that misreads the declaration fails the entry-forms check', case_entry_forms_control),
    ('entry files: a typed repo writes CONTEXT.md with no forwarder or stub; old messages still read', case_entry_forms_typed),
    ('expire: a repo declared after its mailbox stamps the file on disk', case_expire_declared_late),
    ('wait: a present message returns at once, state unchanged', case_wait_present),
    ('wait: wakes on a message sent mid-wait', case_wait_wakes),
    ('wait: timeout exits 3, state unchanged', case_wait_timeout),
    ('refused: wait with a bad receiver, timeout, or interval', case_wait_refused),
    ('wait: ignores a malformed file and another receiver', case_wait_skips),
    ('wait: never prints a body', case_wait_no_body),
    ('wait: a claiming wait is caught', case_wait_claim_control),
    ('backlog: claimed messages listed once, own receiver only, read-only', case_backlog),
    ('findings: one fixed-in, one open, a shapeless body ignored, nothing moved', case_findings),
    ('registry: send to an unregistered receiver is refused', case_registry_refuses_unknown),
    ('registry: send to a reader-less receiver warns, a live one prints its reader', case_registry_warns_reader_less),
    ('sender: default names repo and harness, factory kept', case_default_sender),
    ('sender: default sender is registered once with the repo reader', case_default_sender_registered),
    ('handshake: reader alive and no reader', case_handshake),
    ('messenger: two messages 13 s apart reach the parent by SendMessage in one turn', case_messenger_delivery),
    ('receivers: list shows live and orphaned, expire closes orphans', case_receivers_and_orphans),
    ('activation: reports mailbox, receiver, counts, interval, expiry, limitation and scope', case_activation_report),
    ('lease: one receiver worker, a tested handoff, no duplicate claim or reply', case_lease_handoff),
    ('lease: expired, stalled, failed and early-stopped workers are not listening', case_lease_liveness),
    ('watch: a lapsed watch reads as no reader, and renew clears it', case_watch_lapse),
    ('watch: one process polls, beats and renews, so status reads listening', case_watch_command),
    ('entry files: no versioned plugin path, and the watch loop survives a plugin update', case_entry_survives_update),
    ('beat keeps the window; watch extends it', case_beat_keeps_window),
    ('round trip: new, read, handled, reply, ack, receipt, with no acknowledgment loop', case_round_trip),
    ('pull request form: printed and checked, a value with a line break refused', case_form_prints),
    ('pull request form: every whole form', case_form_whole),
    ('pull request form: every broken form, with its reason', case_form_broken),
    ('pull request form: the help of both commands', case_form_help),
    ('pull request form: the examples of the reference', case_form_reference),
    ('thread: every line of one answer', case_thread_whole),
    ('thread: a late verdict does not count', case_thread_late),
    ('thread: two that take the same request', case_thread_taken),
    ('thread: an answer to what does not count', case_thread_answers),
    ('thread: an edited comment', case_thread_edited),
    ('thread: a broken form', case_thread_broken),
    ('thread: a claimed approval', case_thread_approval),
    ('thread: a file that is not the saved comments', case_thread_input),
)


def run_tests():
    tmp = os.path.realpath(tempfile.mkdtemp(prefix='messages-selftest-'))
    try:
        h = Harness(tmp)
        for label, case in SELFTEST_CASES:
            try:
                case(h)
            except SelftestFail as e:
                reason = str(e)
            except Exception as e:  # any surprise in a case is that case's failure, never a traceback
                reason = f'{type(e).__name__}: {e}'
            else:
                print(f'ok: {label}', flush=True)
                continue
            print(f'messages selftest: FAIL: {label}: {" ".join(reason.split())}', flush=True)
            return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('messages selftest: PASS', flush=True)
    return 0
