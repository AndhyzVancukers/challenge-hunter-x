"""Runner benchmark CHALLENGE HUNTER X.

Menjalankan solver lewat API publik proyek dengan hanya field ``input``
dari generator. Skor per soal: solved-verified, solved-unverified,
failed (termasuk crash dan timeout), atau unavailable (backend tidak
ada, mis. OCR di python sistem). Timeout per soal 30 detik: solver yang
membakar lebih lama dari itu dicatat failed-timeout apa adanya.
"""
import os
import signal
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from generate import build_cases, ec_mul  # noqa: E402

TIMEOUT = 30


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def _dispatch(case):
    """Panggil solver publik. Mengembalikan (solutions, extra)."""
    kind, inp = case["kind"], case["input"]
    if kind == "text":
        from chx.coordinator import solve
        return solve(inp).solutions, {}
    if kind == "hastad":
        from chx.solvers.crypto import hastad_broadcast
        pairs = [(n, c) for n, c in inp["pairs"]]
        return hastad_broadcast(pairs, inp["e"]), {}
    if kind == "aes_ecb":
        from chx.solvers.aes import solve_aes_ecb_hex
        return solve_aes_ecb_hex(inp["key_hex"], inp["ct_hex"]), {}
    if kind == "ecc":
        from chx.solvers.ecc import solve_ecdlp
        return solve_ecdlp(inp["a"], inp["b"], inp["p"],
                           tuple(inp["G"]), tuple(inp["Q"])), {}
    if kind == "sequence":
        from chx.solvers.programming import solve_sequence
        return solve_sequence(inp), {}
    if kind == "forensics_file":
        from chx.solvers.forensics import analyze_file
        return analyze_file(inp), {}
    if kind == "screenshot_file":
        from chx.solvers.screenshot import solve_screenshot
        if not inp or not os.path.exists(inp):
            return [], {"unavailable": "file screenshot tidak dibuat (PIL?)"}
        res = solve_screenshot(inp)
        if res["error"]:
            return [], {"unavailable": res["error"]}
        sols = [s for r in res["results"] for s in r.solutions]
        return sols, {"ocr_text": res["ocr_text"].strip()[:120]}
    if kind == "reverse_file":
        from chx.solvers.reverse import analyze_file, as_solution
        report = analyze_file(inp)
        return [as_solution(inp)], {"mitigations": report.get("mitigations")}
    if kind == "debug":
        from chx.solvers.debugger import run_and_diagnose
        return [], {"debug": run_and_diagnose(inp)}
    raise ValueError(f"kind tidak dikenal: {kind}")


def _score(case, sols, extra):
    """(status, detail) berdasarkan expected + check dari generator."""
    expected, check = case["expected"], case["check"]
    if "unavailable" in extra:
        return "unavailable", extra["unavailable"][:120]
    if check == "debug_fix":
        dbg = extra["debug"]
        if dbg["fix"] and expected in dbg["fix"]["stdout"]:
            return "solved-verified", f"fix jalan ulang: {dbg['fix']['note']}"
        return "failed", f"diagnosis={dbg['diagnosis']}, fix={dbg['fix']}"
    if check == "debug_diagnosis":
        dbg = extra["debug"]
        if dbg["diagnosis"] and dbg["diagnosis"]["error_type"] == expected:
            if dbg["fix"]:
                return "solved-verified", "diagnosis + fix terverifikasi"
            return "solved-unverified", "diagnosis benar, tanpa auto-fix"
        return "failed", f"diagnosis={dbg['diagnosis']}"
    if check == "roots":
        for s in sols:
            try:
                roots = sorted(float(x) for x in s.answer.split(","))
            except ValueError:
                continue
            if roots == sorted(expected):
                return ("solved-verified" if s.verified
                        else "solved-unverified"), s.method
        return "failed", f"jawaban: {[s.answer for s in sols]}"
    if check == "ecc_k":
        inp = case["input"]
        for s in sols:
            try:
                k = int(s.answer)
            except ValueError:
                continue
            if k == expected or ec_mul(k, tuple(inp["G"]),
                                        inp["a"], inp["p"]) == tuple(inp["Q"]):
                return ("solved-verified" if s.verified
                        else "solved-unverified"), f"k={k} via {s.method}"
        return "failed", f"jawaban: {[s.answer for s in sols]}"
    if check == "reverse_flag_nx":
        nx = (extra.get("mitigations") or {}).get("nx")
        for s in sols:
            if expected in s.answer:
                if nx is True:
                    return ("solved-verified" if s.verified
                            else "solved-unverified"), "flag + NX=True"
                return "solved-unverified", f"flag ketemu, NX={nx}"
        return "failed", f"jawaban: {[s.answer[:80] for s in sols]}, NX={nx}"
    # answer_equals / answer_contains
    for s in sols:
        hit = (s.answer == expected if check == "answer_equals"
               else expected in s.answer)
        if hit:
            return ("solved-verified" if s.verified
                    else "solved-unverified"), s.method
    best = sols[0].answer[:80] if sols else "(tidak ada solusi)"
    return "failed", f"terbaik: {best}"


def run_benchmark():
    rows = []
    for case in build_cases():
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(TIMEOUT)
        start = time.time()
        try:
            sols, extra = _dispatch(case)
            status, detail = _score(case, sols, extra)
        except _Timeout:
            status, detail = "failed", f"timeout >{TIMEOUT}s"
        except Exception as exc:  # crash solver = failed, dicatat apa adanya
            status, detail = "failed", f"crash {type(exc).__name__}: {exc}"
        finally:
            signal.alarm(0)
        rows.append({**case, "status": status, "detail": detail,
                     "seconds": round(time.time() - start, 2)})
        print(f"{case['id']:28s} {status:18s} {rows[-1]['seconds']:6.2f}s  {detail}")
    return rows


if __name__ == "__main__":
    rows = run_benchmark()
    from collections import Counter
    print(Counter(r["status"] for r in rows))
    print(f"total waktu: {sum(r['seconds'] for r in rows):.1f}s")
