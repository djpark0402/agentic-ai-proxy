from gateway.addon import is_target_host


def test_claude_ai_matches():
    assert is_target_host("claude.ai") is True


def test_claude_ai_subdomain_matches():
    assert is_target_host("api.claude.ai") is True


def test_anthropic_com_matches():
    assert is_target_host("anthropic.com") is True


def test_anthropic_subdomain_matches():
    assert is_target_host("console.anthropic.com") is True


def test_unrelated_host_does_not_match():
    assert is_target_host("example.com") is False


def test_lookalike_suffix_does_not_match():
    assert is_target_host("notclaude.ai") is False
    assert is_target_host("evil-anthropic.com") is False


def test_host_with_port_matches():
    assert is_target_host("claude.ai:443") is True


def test_empty_host_does_not_match():
    assert is_target_host("") is False
