using ItRained.Core;
using TMPro;
using UnityEngine;

namespace ItRained.UI {
    /// <summary>The HUD's numbers, written into one reused buffer that TMP reads: no string per frame.</summary>
    public static class HudFormat {
        public static readonly Color Warning = new Color32(0xD1, 0x39, 0x2B, 0xFF);   // palette 8, sign red

        private static readonly char[] Buffer = new char[16];

        /// <summary>"1:05"; a started second counts, so 0:00 means the time is up. Red under the session's warning time.</summary>
        public static void Time(TMP_Text label, float seconds, SessionTuning session) {
            label.SetText(Buffer, 0, WriteTime(seconds));
            label.color = seconds < session.TimeWarning ? Warning : Color.white;
        }

        /// <summary>"350 m", rounded up.</summary>
        public static void Distance(TMP_Text label, float metresLeft) => label.SetText(Buffer, 0, WriteDistance(metresLeft));

        /// <summary>
        /// A hint ending in a key in brackets, "Tấp vào lề (D)", without it ("Tấp vào lề"), the key ("D") going in
        /// `key` for the HUD's key cap; a hint with none comes back whole and `key` empty.
        /// </summary>
        public static string SplitKey(string hint, out string key) {
            key = string.Empty;
            int open = hint.LastIndexOf('(');
            if (open < 0 || !hint.EndsWith(")") || hint.Length - open - 2 is < 1 or > 3) {
                return hint;
            }
            key = hint.Substring(open + 1, hint.Length - open - 2);
            return hint.Substring(0, open).TrimEnd();
        }

        internal static int WriteTime(float seconds) {
            int whole = Mathf.CeilToInt(Mathf.Max(0f, seconds));
            int at = Write(whole / 60, 1, 0);
            Buffer[at++] = ':';
            return Write(whole % 60, 2, at);
        }

        internal static int WriteDistance(float metres) {
            int at = Write(Mathf.CeilToInt(Mathf.Max(0f, metres)), 1, 0);
            Buffer[at++] = ' ';
            Buffer[at++] = 'm';
            return at;
        }

        // The digits of a non-negative value at Buffer[at], zero-padded to minDigits; returns the index after them.
        private static int Write(int value, int minDigits, int at) {
            int digits = 1;
            for (int rest = value / 10; rest > 0; rest /= 10) {
                digits++;
            }
            digits = Mathf.Max(digits, minDigits);
            for (int i = digits - 1; i >= 0; i--) {
                Buffer[at + i] = (char)('0' + value % 10);
                value /= 10;
            }
            return at + digits;
        }
    }
}
