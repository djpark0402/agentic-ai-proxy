function FindProxyForURL(url, host) {
    var h = host.toLowerCase();
    if (h === "claude.ai" || dnsDomainIs(h, ".claude.ai") ||
        h === "anthropic.com" || dnsDomainIs(h, ".anthropic.com")) {
        return "PROXY 127.0.0.1:8888";
    }
    return "DIRECT";
}
