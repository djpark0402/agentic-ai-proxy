// The placeholder on the return line is replaced at serve time by
// pac_server.py, using the PROXY_ENDPOINT env var (default 127.0.0.1:8888).
function FindProxyForURL(url, host) {
    var h = host.toLowerCase();
    if (h === "claude.ai" || dnsDomainIs(h, ".claude.ai") ||
        h === "anthropic.com" || dnsDomainIs(h, ".anthropic.com")) {
        return "PROXY __PROXY_ENDPOINT__";
    }
    return "DIRECT";
}
