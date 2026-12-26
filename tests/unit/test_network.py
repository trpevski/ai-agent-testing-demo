import socket

import pytest
from pytest_socket import SocketBlockedError


def test_socket_guard() -> None:
    with (
        pytest.warns(UserWarning, match="socket.socket"),
        pytest.raises(SocketBlockedError),
        socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client,
    ):
        client.connect(("192.0.2.1", 443))


pytestmark = pytest.mark.unit
