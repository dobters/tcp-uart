"""Check Modbus TCP request ownership, admission and reconnect on one listener."""

import socket
import struct
import time


def connect() -> socket.socket:
    deadline = time.monotonic() + 10
    while True:
        try:
            return socket.create_connection(("127.0.0.1", 44503), timeout=2)
        except ConnectionRefusedError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.05)


def request(value: int) -> bytes:
    # Both clients deliberately use the same transaction ID.
    return struct.pack(">HHHBBHH", 7, 0, 6, 1, 6, 0, value)


def expect_echo(client: socket.socket, message: bytes) -> None:
    received = bytearray()
    while len(received) < len(message):
        block = client.recv(len(message) - len(received))
        if not block:
            raise AssertionError("Connection closed before the full response")
        received.extend(block)
    assert received == message, (received, message)


with connect() as first, connect() as second:
    left, right = request(30), request(80)
    first.sendall(left[:5])
    second.sendall(right)
    expect_echo(second, right)
    first.sendall(left[5:])
    expect_echo(first, left)

    first.sendall(right + left)
    second.sendall(left)
    expect_echo(second, left)
    expect_echo(first, right)
    expect_echo(first, left)

    with connect() as extra:
        try:
            assert extra.recv(1) == b""
        except ConnectionResetError:
            pass

    first.close()
    # A round trip on the surviving connection also lets the server reap the closed peer.
    second.sendall(right)
    expect_echo(second, right)
    with connect() as replacement:
        replacement.sendall(left)
        expect_echo(replacement, left)
