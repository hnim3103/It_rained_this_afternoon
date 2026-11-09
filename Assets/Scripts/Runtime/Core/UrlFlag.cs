namespace ItRained.Core {
    /// <summary>Flags in the Web page's address: ?stress starts the Gate 2 stress level.</summary>
    public static class UrlFlag {
        public static bool Has(string url, string flag) {
            int query = string.IsNullOrEmpty(url) ? -1 : url.IndexOf('?');
            if (query < 0) {
                return false;
            }
            foreach (string part in url.Substring(query + 1).Split('&')) {
                if (part.Split('=')[0] == flag) {
                    return true;
                }
            }
            return false;
        }
    }
}