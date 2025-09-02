class WeaponDetector:
    def __init__(self, vocab_file: str = "raw_data/weapon_list.txt"):
        self.terms = self._load_terms(vocab_file)

    def _load_terms(self, file_path: str):
        terms = set()
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                t = line.strip().lower()
                if t:
                    terms.add(t)
        return terms

    def _tokens(self, text: str):
        buf, out = [], set()
        for ch in text.lower():
            if ch.isalnum():
                buf.append(ch)
            else:
                if buf:
                    out.add("".join(buf))
                    buf.clear()
        if buf:
            out.add("".join(buf))
        return out

    def find(self, text: str):
        if not text:
            return []
        tokens = self._tokens(text)
        hits = self.terms.intersection(tokens)
        return sorted(hits)  # deterministic
