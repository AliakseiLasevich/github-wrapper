import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

from importlib.machinery import SourceFileLoader
ghw = SourceFileLoader("ghw", str(Path(__file__).parent.parent / "ghw")).load_module()


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setattr(ghw, "CONFIG_DIR", tmp_path / "config" / "ghw")
    monkeypatch.setattr(ghw, "ACCOUNTS_FILE", tmp_path / "config" / "ghw" / "accounts.yml")
    monkeypatch.setattr(ghw, "STATE_FILE", tmp_path / "config" / "ghw" / "state.json")
    return tmp_path


def test_save_load_roundtrip():
    accts = [{"login": "alice", "name": "Alice", "email": "a@x.io",
              "ssh_key": "/home/u/.ssh/id_ed25519_alice",
              "ssh_host": "github.com-alice", "protocol": "ssh"}]
    ghw.save_accounts(accts)
    assert ghw.load_accounts() == accts


def test_get_account_case_insensitive():
    ghw.save_accounts([{"login": "Alice"}, {"login": "bob"}])
    assert ghw.get_account("ALICE")["login"] == "Alice"
    assert ghw.get_account("nope") is None


def test_key_slug():
    assert ghw.key_slug("Vectorgram-AI") == "vectorgram-ai"
    assert ghw.key_slug("a/b_c") == "a-b-c"


def test_pubkey_fingerprint_ignores_comment():
    a = "ssh-ed25519 AAAAxyz alice@host"
    b = "ssh-ed25519 AAAAxyz bob@host"
    assert ghw.pubkey_fingerprint(a) == ghw.pubkey_fingerprint(b)


def test_rewrite_urls():
    acct = {"ssh_host": "github.com-vg"}
    assert ghw.rewrite_urls(["git", "clone", "git@github.com:o/r.git"], acct) == \
        ["git", "clone", "git@github.com-vg:o/r.git"]
    assert ghw.rewrite_urls(["git", "clone", "https://github.com/o/r.git"], acct) == \
        ["git", "clone", "git@github.com-vg:o/r.git"]
    assert ghw.rewrite_urls(["git", "clone", "git@github.com:o/r.git"], {}) == \
        ["git", "clone", "git@github.com:o/r.git"]


def test_git_env_args_identity_and_host():
    args = ghw.git_env_args({"name": "N", "email": "e@x", "ssh_host": "github.com-vg"}, [])
    assert args == ["-c", "user.name=N", "-c", "user.email=e@x",
                    "-c", "url.git@github.com-vg:.insteadOf=git@github.com:"]


def test_update_account_persists():
    ghw.save_accounts([{"login": "alice"}])
    ghw.update_account({"login": "alice", "ssh_key": "/k"})
    assert ghw.load_accounts()[0]["ssh_key"] == "/k"


def test_menu_numbered_fallback(monkeypatch, capsys):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr("builtins.input", lambda prompt="": "2")
    assert ghw.menu("Pick", ["one", "two"]) == 1


def test_completion_bash():
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ghw.cmd_completion("bash")
    assert "complete -F _ghw ghw" in buf.getvalue()


def test_main_help(capsys):
    assert ghw.main(["--help"]) == 0
    assert "multi-account wrapper" in capsys.readouterr().out
