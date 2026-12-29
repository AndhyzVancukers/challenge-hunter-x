"""Verification Engine V4.

Aturan keras: status solved-verified hanya boleh ditopang bukti
independen (models.PROOF_TYPES). Pola flag{...} BUKAN bukti: pencarian
kunci Vigenere/XOR/Caesar dapat memaksa pola itu muncul dari kunci yang
salah, persis 4 false positive benchmark V3.

Mesin ini mengaudit setiap Solution yang keluar dari solver:
1. verified tanpa proof sah -> diturunkan ke solved-unverified.
2. Kandidat terbaik yang masuk akal -> solved-unverified.
3. Sisanya tetap candidate.
"""
from .models import PROOF_TYPES

# Skor bahasa minimum agar kandidat terbaik layak disebut jawaban
# (solved-unverified), bukan sekadar kandidat.
_PLAUSIBLE_SCORE = 3.0


def audit_solution(sol):
    """Tegakkan aturan verified pada satu Solution. Mengembalikan sol."""
    if sol.verified and sol.proof not in PROOF_TYPES:
        # Klaim verified tanpa bukti independen: turunkan, catat sebabnya.
        sol.verified = False
        sol.proof = ""
        sol.status = "solved-unverified"
        note = "klaim verified diturunkan: tanpa bukti independen"
        sol.evidence = f"{sol.evidence}; {note}" if sol.evidence else note
    elif sol.verified:
        sol.status = "solved-verified"
    return sol


def audit_result(result):
    """Audit semua solusi, tetapkan status, urutkan verified dulu."""
    for sol in result.solutions:
        audit_solution(sol)
    result.solutions.sort(key=lambda s: (s.score, s.verified), reverse=True)
    # Hanya jawaban teratas boleh verified. Dekode deterministik
    # alternatif juga "eksak" tetapi bukan jawaban soal; membiarkannya
    # verified adalah verified semu (temuan benchmark V4).
    for sol in result.solutions[1:]:
        if sol.verified:
            sol.verified = False
            sol.proof = ""
            sol.status = "candidate"
            sol.evidence = "alternatif, bukan jawaban teratas"
    if result.solutions:
        best = result.solutions[0]
        if best.verified and best.proof == "exact-decode-chain" \
                and best.score < 12.0:
            # Rantai eksak tetapi hasil tidak koheren: kemungkinan
            # tafsir encoding yang salah.
            best.verified = False
            best.proof = ""
            best.status = "solved-unverified"
            best.evidence = "dekode eksak tetapi hasil tidak koheren"
    if result.solutions:
        best = result.solutions[0]
        if not best.verified and best.score >= _PLAUSIBLE_SCORE:
            best.status = "solved-unverified"
    return result
