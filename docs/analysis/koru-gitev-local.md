---
{
  "schema": "wellmanifest.docs/document/v1",
  "id": "koru-gitev-local",
  "kind": "analysis",
  "version": 1,
  "title": "Lokalna refaktoryzacja w Koru z GitEv i Qwen 3.5 4B",
  "status": "proposed",
  "owner": "semcod/koru",
  "scope": "repository",
  "created": "2026-12-16",
  "updated": "2026-12-26",
  "review_after": "2027-03-16",
  "source_revision": "64bba92967b73d36b5127e5b6c3bea6f14e587c9",
  "affected_repositories": ["semcod/koru"],
  "evidence": [
    "repo://semcod/koru/docs/assets/koru-gitev/koru.gif",
    "receipt:koru-gitev/sha256:cc991d79f4eae86aba50c0bf8a018e9cb99f4e915aced1d5b2173876e85d8a8e",
    "receipt:koru-gitev/sha256:9fab7a4f172125b1424d7e6393a9d699e165ba003290bed00009eb3e8d80131d",
    "receipt:koru-gitev/sha256:f5bc1fcc05d811634818fc81ec204f673b63f7c661d65e1e218c522b5e3c0f88",
    "receipt:koru-gitev/sha256:0992c2aa831107d0203b3065d579b6cdd79c87aa2427bfbb6873fe7c9287a3d9",
    "receipt:koru-gitev/sha256:5589be7b239d7feeeb38ed0da63c06dd1c26c6570e7fd33a4fa0063be063da84"
  ]
}
---

# Lokalna refaktoryzacja w Koru z GitEv i Qwen 3.5 4B

**Koru skróciło funkcję obliczającą wartość koszyka z pięciu wierszy do dwóch.**
GitEv sprawdził składnię i uruchomił pięć testów przed zmianą i po niej.
Wszystkie przeszły. Na rozgrzanej karcie RTX 4060 mediana czasu odpowiedzi
wyniosła **2,49 s przez llama.cpp** i **2,89 s przez Ollamę**.

> **Stan na 2026-12-26:** opcji `--gitev` nie ma jeszcze w gałęzi `main`. Pochodzi
> z nieopublikowanej wersji pilotażowej (ticket-509), więc poniższych poleceń nie da
> się uruchomić w wydanym Koru. Pomiary z 2026-12-16 podano za autorem pilotażu
> i nie powtórzono ich przed publikacją.

![Koru pokazuje kod wejściowy koszyka, wynik testów, zmianę pętli na sum i zapisany plik.](../assets/koru-gitev/koru.gif)

[Otwórz nagranie GIF](../assets/koru-gitev/koru.gif) · 21,18 s · 1104 × 680 px

<!-- docs:section question -->
## Pytanie

Czy Koru potrafi zlecić modelowi lokalnemu pojedynczą zmianę, zweryfikować
ją przy użyciu GitEv i zapisać tylko wskazany plik? Czy bezpośrednie
wywołanie llama.cpp skraca czas oczekiwania na odpowiedź?

<!-- docs:section scope -->
## Zakres pilotażu

Test objął lokalną wersję Koru z zadania 509 na bazie wskazanej w metadanych.
Środowisko zawierało GitEv `0.7.16.dev0` z rewizji
`d79bb6603b294bced288615b3c0b817a91308e3e`, Python 3.12 i Docker.
Przykład to samodzielny moduł `cart.py` i testy `unittest` w katalogu
`tests/`. Przypadki obejmują pusty koszyk, jeden produkt, kilka produktów,
zwrot i wejście w postaci generatora.

<!-- docs:section method -->
## Jak uruchomić zadanie

W środowisku Koru z obsługą `--gitev` zainstaluj pakiet GitEv. Przy
sąsiadujących repozytoriach można użyć
`uv pip install --python .venv/bin/python ../gitev/semcod/gitev`.
Docker musi mieć lokalnie obraz
`python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`.
Sondy GitEv działają bez sieci, z plikami zamontowanymi tylko do odczytu.

Ustaw `DEMO` na katalog przykładu z oryginalnym plikiem i testami.
Z katalogu Koru wywołaj podgląd. Na komputerze pilotażowym kopię do
powtórzenia testu wskazuje polecenie
`export DEMO="$PWD/.subactor/recovery/koru-gitev-pilot-20261216/smoke"`.

```bash
.venv/bin/koru task --gitev --project "$DEMO" --files cart.py \
  --model qwen3.5:4b \
  "Replace the loop in total_price with sum and a generator expression."
```

- Standardowo Koru uruchamia lokalny `llama-server` na czas zadania.
  Odczytuje wagi Qwen z lokalnego magazynu Ollamy. Własny plik wskaż
  przez `--gguf /ścieżka/model.gguf`, a binarkę przez `KORU_LLAMA_SERVER`.
- Na nagraniu serwer był już rozgrzany. Opcja `--llama-port 18864` wskazywała
  działającą usługę na `127.0.0.1` z aliasem `qwen3.5:4b`. Port dotyczył
  wyłącznie tego przebiegu.
- Dodaj `--apply`, aby zapisać wynik po pozytywnych testach. Kolejne wywołanie
  generuje propozycję ponownie. GitEv sprawdza skrót wejścia, jednoznaczność
  zamiany i składnię. Koru porównuje zawartość pliku i testów ponownie przed zapisem.
- W wersji pilotażowej tryb działa od razu. Zwykłe `koru task` bez `--gitev` zachowuje dotychczasową
  obsługę kolejki.

<!-- docs:section evidence -->
## Co zmienił model

```diff
 def total_price(items):
-    total = 0
-    for item in items:
-        total += item["price"] * item["qty"]
-    return total
+    return sum(item["price"] * item["qty"] for item in items)
```

W przebiegu z nagrania odpowiedź modelu zajęła **2,386 s**. Koru zgłosiło
`applied`. Sprawdzenie zapisanego pliku potwierdziło skrót zwrócony przez CLI.
Czas wyświetlania klatek dostosowano do czytania terminala.

| Artefakt | SHA-256 |
| --- | --- |
| Plik wejściowy | `302482b9cb231eef4976516b00e90b36a622a63734bb76e681475585bf609abe` |
| Wynik | `df828f18e29cdc65161714b4accd9f124f0b84cedec8c3f5276ef04ff9e5bf78` |
| GIF | `35bca6967329f56ffdb5100164c9f6505ce7af63974a5e881f5ec28354649b33` |

<!-- docs:section facts -->
## Pomiary szybkości

Oba interfejsy otrzymały identyczne polecenie, treść pliku i schemat
odpowiedzi. Użyto tych samych wag GGUF, kontekstu 4096, temperatury 0,
limitu 768 tokenów i wyłączonego trybu rozumowania. W każdej serii pominięto
pierwszą odpowiedź. Trzy kolejne odpowiedzi miały po 149 tokenów i dały
identyczny skrót pliku po walidacji.

| Dostęp do modelu | Czasy odpowiedzi po rozgrzaniu w sekundach | Mediana |
| --- | --- | ---: |
| llama.cpp bezpośrednio, GPU | 4,577 · 2,354 · 2,493 | 2,493 s |
| Ollama, wszystkie 33 warstwy na GPU | 2,874 · 2,893 · 3,099 | 2,893 s |
| Ollama, głównie CPU | 36,352 · 30,051 · 37,339 | 36,352 s |
| llama.cpp bezpośrednio, zajęta karta i praca głównie na CPU | 51,385 · 48,438 · 40,240 | 48,438 s |

Zmierzono czas żądania HTTP wraz z odbiorem odpowiedzi. Uruchomienie serwera,
ładowanie wag i testy w kontenerach są poza tym pomiarem. Pełne użycie GPU
przez Ollamę potwierdziły logi osobnej instancji i `size_vram == size`.
Bezpośredni serwer zajmował 2888 MiB pamięci karty w szybkiej serii
i około 208 MiB w dodatkowym pomiarze pod obciążeniem. Obie serie przy
ograniczonej pamięci GPU miały różne obciążenie w tle.

Osobna próba z katalogu głównego Koru obejmowała samoczynne uruchomienie
serwera, dwie serie sond Dockera i zamknięcie serwera. Przy zajętej karcie
podgląd trwał 95,28 s, z czego 57,32 s zajęło żądanie do modelu. Plik
pozostał bez zmian. W próbie z pominiętym testem Koru przerwało zadanie
przed wywołaniem modelu pomimo podania `--apply`.

<!-- docs:section hypotheses -->
## Jak interpretować wynik

Wariant bezpośredni miał o 0,40 s krótszą medianę na GPU. Nakładające się
zakresy czasów i zmienne obciążenie komputera nie pozwalają przypisać całej
różnicy interfejsowi. Znacznie większy wpływ miało to, czy model mieścił
się w wolnej pamięci GPU.

<!-- docs:section limitations -->
## Ograniczenia

To jeden krótki przykład i trzy pomiary na konfigurację. Serie na GPU
przeprowadzono kolejno. Ponowne użycie tego samego polecenia może sprzyjać
pamięci podręcznej. Pierwsze uruchomienie może trwać znacznie dłużej.

Adapter kopiuje do sond jeden plik UTF-8 do 12 000 bajtów i pliki
`tests/**/*.py`. Projekt wymagający innych modułów, danych lub dodatkowych
zależności potrzebuje szerszego przygotowania środowiska. Zaliczone testy
pokrywają tylko sprawdzone przypadki.

<!-- docs:section recommendations -->
## Zalecenia

Do serii refaktoryzacji utrzymuj rozgrzany serwer llama.cpp i podawaj
jego lokalny port. Przy pojedynczym zadaniu wystarczy uruchomienie
automatyczne. Zacznij od podglądu, sprawdź różnice i po zapisie uruchom
pełne testy właściwego projektu.
