"""F-002 step 6: TCP sender (design.md section 7; AC-1.4, 5.2, 5.3)."""

from __future__ import annotations

import select
import socket
import time

import pytest
from sim_helpers import LocalListener

from simulator.sender import SendError, TcpSender


@pytest.fixture
def net(monkeypatch):
    """listener, sender, and settle(): waits until the listener's last action reaches the sender."""
    seen, connect = [], socket.socket.connect

    def record(sock, address):
        seen.append(sock)
        return connect(sock, address)

    def settle():
        if not seen:
            return time.sleep(0.2)
        assert select.select([seen[-1]], [], [], 2)[0], "nothing arrived at the sender"

    monkeypatch.setattr(socket.socket, "connect", record)
    listener = LocalListener()
    sender = TcpSender("127.0.0.1", listener.port, timeout_s=1.0)
    yield listener, sender, settle
    sender.close()
    listener.close()


def test_one_connection_until_closed(net):
    listener, sender, _ = net
    sender.send(b"one\n")
    first = listener.accept()
    sender.send(b"two\n")
    assert not listener.pending(), "opened a second connection"
    sender.close()
    sender.close()
    assert listener.read(first, 100) == b"one\ntwo\n", "close() did not close the connection"
    sender.send(b"three\n")
    assert listener.read(listener.accept(), 6) == b"three\n"


@pytest.mark.parametrize("abort", [False, True], ids=["closed", "reset"])
def test_reconnects_after_listener_drops(net, abort):
    listener, sender, settle = net
    sender.send(b"one\n")
    first = listener.accept()
    assert listener.read(first, 4) == b"one\n"
    listener.drop(first, abort)
    settle()
    sender.send(b"two\n")
    assert listener.pending(), "did not reconnect"
    assert listener.read(listener.accept(), 4) == b"two\n"


def test_incoming_bytes_are_discarded(net):
    listener, sender, settle = net
    sender.send(b"one\n")
    connection = listener.accept()
    connection.sendall(b"x" * 10000)
    settle()
    began = time.monotonic()
    sender.send(b"two\n")
    sender.send(b"three\n")
    assert time.monotonic() - began < 0.5, "incoming bytes blocked the send"
    assert listener.read(connection, 14) == b"one\ntwo\nthree\n"
    assert not listener.pending(), "incoming bytes caused a reconnect"


def test_connect_errors_then_listener_appears():
    with pytest.raises(SendError) as error:
        TcpSender("a..b", 9, timeout_s=1.0).send(b"x\n")
    assert str(error.value) in ("UnicodeError", "UnicodeEncodeError"), "bad host name"
    free = LocalListener()
    free.close()
    sender = TcpSender("127.0.0.1", free.port, timeout_s=3.0)
    with pytest.raises(SendError) as error:
        sender.send(b"lost\n")
    assert str(error.value) == "ConnectionRefusedError"
    listener = LocalListener(free.port)
    sender.send(b"next\n")
    sender.close()
    assert listener.read(listener.accept(), 100) == b"next\n", "failed frame must not be resent"
    listener.close()


def test_failed_write_drops_the_connection(net, monkeypatch):
    listener, sender, _ = net
    sender.send(b"one\n")
    first = listener.accept()

    def fail(sock, data, *flags):
        raise BrokenPipeError("boom")

    with monkeypatch.context() as patch:
        patch.setattr(socket.socket, "sendall", fail)
        with pytest.raises(SendError) as error:
            sender.send(b"lost\n")
    assert str(error.value) == "BrokenPipeError"
    assert listener.read(first, 100) == b"one\n", "socket not closed after a failure"
    sender.send(b"two\n")
    assert listener.read(listener.accept(), 4) == b"two\n"
