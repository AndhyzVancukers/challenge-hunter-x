from dataclasses import dataclass, field

# Status jawaban (V4, tegas terpisah):
# - "candidate": kandidat mentah dari solver, belum dinilai layak jawab.
# - "solved-unverified": jawaban terbaik yang masuk akal, TANPA bukti
#   independen. Pencarian kunci/shift (Vigenere, XOR, Caesar) selalu
#   berhenti di sini: re-encrypt dengan kunci temuan selalu round-trip
#   walau kuncinya salah, jadi itu bukan bukti.
# - "solved-verified": ada bukti independen yang dapat dicek ulang
#   (proof di bawah), bukan sekadar pola flag{...}.
STATUSES = ("candidate", "solved-unverified", "solved-verified")

# Jenis bukti yang boleh menopang status verified. Pola flag TIDAK ada
# di daftar ini dengan sengaja (penyebab 4 verified semu di V3).
PROOF_TYPES = (
    "exact-decode-chain",      # rantai transformasi deterministik tanpa pencarian
    "given-key-decrypt",       # dekripsi dengan kunci yang diberikan soal
    "rsa-pow-check",           # pow(m, e, n) == c
    "ecc-point-check",         # k*G == Q
    "math-substitution",       # substitusi balik ke persamaan
    "assert-rerun",            # kode dijalankan ulang dan assert lolos
    "exact-bytes-in-file",     # string persis ada di bytes file
    "discriminant-check",      # fakta matematika tercek langsung
    "structural-checksum",     # CRC32 struktur file sah (PNG/ZIP, proof.py)
)


@dataclass
class Challenge:
    text: str
    category: str = "unknown"
    source: str = "cli"


@dataclass
class Solution:
    method: str
    answer: str
    explanation: str
    score: float = 0.0
    verified: bool = False
    evidence: str = ""
    proof: str = ""            # salah satu PROOF_TYPES bila verified
    status: str = "candidate"

    def mark_verified(self, proof, evidence):
        """Satu-satunya jalan resmi menuju verified: bukti independen."""
        if proof not in PROOF_TYPES:
            raise ValueError(f"proof tidak dikenal: {proof!r}")
        self.verified = True
        self.proof = proof
        self.evidence = evidence
        self.status = "solved-verified"
        return self


@dataclass
class Result:
    challenge: Challenge
    solutions: list = field(default_factory=list)

    @property
    def best(self):
        return max(self.solutions, key=lambda s: (s.score, s.verified),
                   default=None)
