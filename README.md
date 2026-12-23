# Prompt engineering – klasifikacija e-mailova

Seminarski projekat iz predmeta Računarski alati.
Cilj: izmjeriti uticaj promjene prompta na klasifikaciju 30 sintetičkih poslovnih e-mailova. Projekat je originalan edukativni primjer, inspirisan nastavnim repozitorijumom, bez kopiranja podataka klijenata.

## Šta se poredi
- A – zero-shot: kategorije i isti JSON format, bez primjera.
- B – few-shot: uloga, definicije kategorija, prioriteti, ograničenja i šest zasebnih primjera.
- Isti model, temperatura 0, maksimalno 100 izlaznih tokena, iste poruke, svaki zahtjev bez prethodne istorije.
- Oznake: PONUDA, RACUN, PODRSKA, REKLAMACIJA, SPAM, OSTALO. Referentna oznaka se ne šalje modelu.

## Pokretanje (Windows, bez API ključa)
1. Instalirati Python 3.10 ili noviji sa https://www.python.org/downloads/ (po želji označiti Add Python to PATH).
2. Instalirati Ollama sa https://ollama.com/download/windows i pokrenuti aplikaciju.
3. U CMD-u izvršiti:
   ```
   ollama pull llama3.2:1b
   ollama pull llama3.2:3b
   ollama list
   ```
4. Raspakovati ZIP. Otvoriti folder `prompt-engineering`, u adresnu traku File Explorera upisati `cmd` i Enter.
5. Pokrenuti automatske testove (bez modela):
   ```
   py -m unittest discover -s tests -v
   ```
6. Izvršiti stvarni eksperiment:
   ```
   py run_experiment.py --provider ollama --model llama3.2:1b
   py run_experiment.py --provider ollama --model llama3.2:3b --out results_3b
   ```
   Ako naredba `py` nije dostupna, upotrijebiti `python`. Dodatne Python biblioteke nisu potrebne.
   Skripta šalje 60 zahtjeva po modelu, ukupno 120 za oba prikazana izvršavanja. Trajanje zavisi od računara. Ne mijenjati promptove i skup poruka nakon početka mjerenja.
7. U folderu `results` nastaju `results.csv` (svaki odgovor) i `summary.json` (metrike, konfiguracija i kontrolni otisci ulaza). Za seminarski zadržati oba fajla i snimak ekrana završenog stvarnog izvršavanja. Za ponavljanje koristiti `--out results_run2`, da se prethodni rezultat ne prepiše.

Ako lokalni server nije dostupan, pokrenuti Ollama; po potrebi u drugom CMD prozoru `ollama serve`. Ako je server već pokrenut i port zauzet, nije potrebno ponovno pokretanje. Prva API greška prekida izvođenje; nekompletan rezultat nije valjan za direktno poređenje. Po otklanjanju greške izabrati novi folder rezultata.

## Alternativa: DeepSeek API (opciono, naplata prema provajderu)
U CMD-u lokalno postaviti vlastiti ključ:
```
set DEEPSEEK_API_KEY=OVDJE_VLASTITI_KLJUC
py run_experiment.py --provider deepseek --model deepseek-flash --out results_deepseek
```
Ne objavljivati ključ, ni stvarne poruke. Model se može promijeniti parametrom `--model`; u jednom poređenju koristiti isti model. DeepSeek opcija koristi non-thinking režim. DeepSeek nije korišten u prikazanom eksperimentu.

## Struktura
- `run_experiment.py` — učitavanje i provjera poruka, HTTP pozivi, validacija, metrike i rezultati.
- `prompts/zero_shot.txt`, `prompts/few_shot.txt` — dva prompta.
- `data/emails.csv` — 30 sintetičkih primjera sa referentnim oznakama.
- `tests/test_experiment.py` — sedam jediničnih i funkcionalnih testova.
- `test_log.txt` — stvaran izlaz izvršenih programskih testova pri pripremi (bez LLM-a).

## Mjerenje
Tačnost = broj ispravnih klasifikacija / broj uspješnih API odgovora × 100.
Validnost = broj odgovora koji zadovoljavaju propisani JSON format i oznaku / broj uspješnih API odgovora × 100.
Nevalidan JSON je netačan odgovor. Greška komunikacije bilježi se odvojeno. Za zaključak se zahtijeva 30 uspješnih poziva po varijanti; poboljšanje je razlika tačnosti u procentnim poenima. Tačnost nije garantovana; rezultat može ostati isti ili biti lošiji.

## Objava na GitHub-u
Objavljivati samo kod, sintetičke podatke i provjerene rezultate. U `.gitignore` su isključeni novi lokalni rezultati; folder `evidence` sadrži originalne odobrene izlazne datoteke. Ne objavljivati API ključeve, lične podatke ili stvarnu poslovnu poštu.

## Literatura i nastavni materijal
- E. Islamović, Računarski alati – radna skripta, 2026.
- Nastavni repozitorijum: https://github.com/codexBA/ai-trening-racunarski-alati-student
- Ollama: https://docs.ollama.com/api/openai-chat-completions
- DeepSeek: https://api-docs.deepseek.com/api/create-chat-completion/
- OpenAI: https://developers.openai.com/api/docs/guides/prompt-engineering
- Brown et al., Language Models are Few-Shot Learners (2020).
- Wei et al., Chain-of-Thought Prompting Elicits Reasoning in Large Language Models (2022).

## Status i upotreba AI
ChatGPT je korišten za izradu nacrta, konstrukciju sintetičkih primjera, početnu implementaciju i testove. Student je instalirao Python i Ollama, izvršio sedam programskih testova na svom računaru i oba stvarna LLM eksperimenta. Originalni rezultati uključeni su u evidence/.

## Stvarni rezultati (23.12.2026.)
Python 3.14.7, Ollama 0.40.25, temperatura 0, max_tokens 100. Za svaki model: 30 e-mailova × 2 prompta. Nema API grešaka. SHA-256 otisci ulaznih datoteka podudaraju se sa oba originalna sažetka.

| Model | Prompt | Tačno / 30 | Tačnost | Validan izlaz |
|---|---|---:|---:|---:|
| llama3.2:1b | A | 0 | 0,00% | 3,33% |
| llama3.2:1b | B | 1 | 3,33% | 10,00% |
| llama3.2:3b | A | 8 | 26,67% | 60,00% |
| llama3.2:3b | B | 27 | 90,00% | 100,00% |

Promjena tačnosti: +3,33 procentna poena (1B) i +63,33 procentna poena (3B). Model 3B sa B ima greške E04, E29 i E30. Ovaj mali sintetički skup ne garantuje iste rezultate na stvarnoj pošti. Varijanta B mijenja nekoliko osobina odjednom; ne može se izolovati pojedinačni uticaj primjera, uloge i pravila.

- `evidence/llama3.2-1b/`: originalni results.csv i summary.json, prvi model.
- `evidence/llama3.2-3b/`: originalni results.csv i summary.json, drugi model.
