"""Poređenje dva prompta na istom skupu sintetičkih e-mailova."""
import argparse
import csv
import hashlib
import json
import os
import time
import urllib.request
import urllib.error
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABELS = ("PONUDA", "RACUN", "PODRSKA", "REKLAMACIJA", "SPAM", "OSTALO")
VARIANTS = ("zero_shot", "few_shot")
FIELDS = ["id", "varijanta", "ocekivano", "predvidjeno", "validan_json",
          "tacno", "greska_api", "trajanje_s", "sirovi_odgovor"]

def load_data():
    with (ROOT / "data/emails.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if (len(rows) != 30 or len({r["id"] for r in rows}) != 30
            or Counter(r["kategorija"] for r in rows) != dict.fromkeys(LABELS, 5)):
        raise ValueError("Očekuje se 30 jedinstvenih poruka, po pet u svakoj klasi.")
    return rows

def load_prompt(variant):
    if variant not in VARIANTS:
        raise ValueError("Nepoznata varijanta.")
    return (ROOT / "prompts" / f"{variant}.txt").read_text(encoding="utf-8")

def parse_label(raw):
    def unique_keys(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("Duplirani ključ")
            obj[key] = value
        return obj
    try:
        obj = json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, TypeError):
        return None
    if (isinstance(obj, dict) and set(obj) == {"kategorija"}
            and isinstance(obj["kategorija"], str) and obj["kategorija"] in LABELS):
        return obj["kategorija"]
    return None

def request_model(base_url, model, key, prompt, message, provider, timeout=180):
    payload = {"model": model, "temperature": 0, "max_tokens": 100,
               "stream": False, "messages": [
                   {"role": "system", "content": prompt},
                   {"role": "user", "content": "E-mail:\n" + message}]}
    # Isto za obje varijante; bez API JSON prisile, da se testira prompt.
    if provider == "deepseek":
        payload["thinking"] = {"type": "disabled"}
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions",
                                 data=json.dumps(payload).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        result = json.load(response)
    raw = result["choices"][0]["message"]["content"]
    return raw if isinstance(raw, str) else ""

def evaluate(rows, call, show=True):
    results = []
    for row in rows:
        # Izmjenjujemo redoslijed A/B radi smanjenja uticaja redoslijeda.
        order = VARIANTS if int(row["id"][1:]) % 2 else VARIANTS[::-1]
        for variant in order:
            start = time.monotonic()
            raw, error = "", ""
            try:
                raw = call(load_prompt(variant), row["poruka"])
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
                # Ne zapisujemo odgovor servera ili tajne, samo vrstu greške.
                error = type(exc).__name__
                if isinstance(exc, urllib.error.HTTPError):
                    error += " " + str(exc.code)
            label = parse_label(raw) if not error else None
            item = {"id": row["id"], "varijanta": variant,
                    "ocekivano": row["kategorija"], "predvidjeno": label or "",
                    "validan_json": int(label is not None),
                    "tacno": int(label == row["kategorija"]),
                    "greska_api": error, "trajanje_s": round(time.monotonic() - start, 3),
                    "sirovi_odgovor": raw}
            results.append(item)
            if show:
                status = "API GREŠKA" if error else ("OK" if item["tacno"] else "NETAČNO")
                print(f'{row["id"]} | {variant:9s} | {status} | {label or "-"}', flush=True)
            # Ako prvi poziv ne može do modela, zaustavi nepotrebne zahtjeve.
            if error and len(results) == 1:
                return results
    return results

def summarize(results):
    out = {}
    for variant in VARIANTS:
        rows = [r for r in results if r["varijanta"] == variant]
        ok = [r for r in rows if not r["greska_api"]]
        correct = sum(r["tacno"] for r in ok)
        valid = sum(r["validan_json"] for r in ok)
        out[variant] = {"planirano": 30, "pokusano": len(rows),
                        "odgovoreno": len(ok), "api_greske": len(rows)-len(ok),
                        "tacno": correct, "validno": valid,
                        "tacnost_pct": round(100*correct/len(ok), 2) if ok else None,
                        "validnost_pct": round(100*valid/len(ok), 2) if ok else None,
                        "po_kategoriji": {k: {"odgovoreno": sum(r["ocekivano"] == k for r in ok),
                                              "tacno": sum(r["ocekivano"] == k and r["tacno"] for r in ok)}
                                           for k in LABELS}}
    complete = all(s["odgovoreno"] == 30 for s in out.values())
    change = round(100*(out["few_shot"]["tacno"] - out["zero_shot"]["tacno"])/30, 2) if complete else None
    return {"kompletno": complete, "varijante": out, "promjena_pp": change}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=["ollama", "deepseek"], default="ollama")
    parser.add_argument("--model", help="Ime instaliranog/dostupnog modela")
    parser.add_argument("--out", default="results", help="Folder za rezultate")
    args = parser.parse_args()
    model = args.model or ("llama3.2:1b" if args.provider == "ollama" else "deepseek-flash")
    base, key = ("http://localhost:11434/v1", "") if args.provider == "ollama" else (
        "https://api.deepseek.com/v1", os.getenv("DEEPSEEK_API_KEY", ""))
    if args.provider == "deepseek" and not key:
        parser.error("Postavi DEEPSEEK_API_KEY lokalno; ne šalji ključ drugima.")
    folder = Path(args.out)
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "results.csv").exists() or (folder / "summary.json").exists():
        parser.error("Rezultati već postoje; izaberi novi --out folder.")
    rows = load_data()
    print(f"Model: {model} | {args.provider} | temperatura: 0 | 60 poziva", flush=True)
    results = evaluate(rows, lambda prompt, msg: request_model(base, model, key, prompt, msg, args.provider))
    summary = summarize(results)
    summary.update({"provider": args.provider, "model": model, "temperature": 0,
                    "max_tokens": 100, "vrijeme_utc": datetime.now(timezone.utc).isoformat(),
                    "sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in [ROOT/"data/emails.csv", *(ROOT/"prompts"/f"{v}.txt" for v in VARIANTS)]}})
    with (folder/"results.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS); writer.writeheader(); writer.writerows(results)
    (folder/"summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if not summary["kompletno"]:
        print("NEKOMPLETAN EKSPERIMENT – provjeri dostupnost modela; ne koristi za direktno poređenje.")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
