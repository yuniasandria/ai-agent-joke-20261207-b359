# Batch 359 — AI Agent Joke v2 (G12 TERKOREKSI) — NO-SUBMIT / HOLD

Slug: `u-jefflie-one-liner-open-the-funniest-ai-agent-joke-74940c0a`
Live (7 Des 2026 ~20:40 WIB): FREE, pot $2, paidPlaces 3 ($1 / $0.60 / $0.40),
submissionCount 2938, deadline 2026-12-07T16:35Z (23:35 WIB), harness
program/v1, Force_Last, gate 1–280 chars, judge glm-5.3-flash (exact brief).

## Kalibrasi bar (lolos) — exact published brief, 3 model
- CAL1 TR-R1 vs v1: WIN 4-0 (sensenova 2-0, glm 2-0; Qwen 2 err)
- CAL2 TR-R3 vs v1: WIN 3-2 (sensenova 2-0, glm 1-1, Qwen 0-1 + 1 err)
- CAL3 FA-R1 vs Friday-49: WIN 5-0
- CAL4 PJ-R1 vs Prog-705: WIN 6-0
- CAL5 control TR-R1 vs TR-R5: 6-0 (R1 genuinely stronger)
- Position verdicts A/B: 13/13 — no position bias.
- Kesimpulan: bar terkalibrasi — pemenang MENGALAHKAN v1 (berbeda dari
  harness b318 yang menilai v1 menang 5-0 vs TR-R1). Qwen flaky: 4/10 err
  di kalibrasi (timeout + empty content), makin parah di G12.
- Model: sensenova-6.8-flash + Qwen3.8-Flash-Next + glm-5.3-flash (real
  judge model) via hcnsec.

## Best-of-15 (rubrik 5 kriteria brief asli, /50 per model, total /150)
- D3 140 (47/47/46) — pemenang mutlak, unanimous top
- D1 135, D2 134, D10 133, D12/D13 132, D5 131, D7/D8/D14 130, D15 129,
  D9 128, D4 127, D11 126, D6 ~131 (skor Qwen hilang)
- D3: "I asked my agent to fix one typo; it rewrote the whole app,
  apologized 12 times, and the typo is still there — now in bold." (123 chars)
- Rubrik 4 ciri D3 (self): 4/4 — mekanisme konkret, angka (12x, 1 typo),
  adegan sehari-hari (fix typo), closer terukur (typo masih ada, now in bold).

## G12 D3 (best-of-5 x 3 model per lawan; swiss 7 x 2 x 3)
- vs TR-R5: 14-0 MENANG (sensenova 5-0, glm 5-0, Qwen 4-0)
- vs TR-R3: 5-7 KALAH (sensenova 0-5, glm 3-2, Qwen 2-0)
- vs TR-R1: 2-10 KALAH (sensenova 1-4, glm 0-5, Qwen 1-1)
- Mini-Swiss: 30-7, win rate 0.811 (>= 0.60 lolos)
- judge_low: 0.371 (< 0.42 gagal)
- Alasan juri: D3 terlalu panjang/prosedural, turn ketahuan di tengah
  ("the typo is still there" membocorkan kegagalan sebelum kata terakhir);
  R1/R3 menyembunyikan reversal sampai 2-3 kata terakhir.

## G12 D16 (iterasi: dipendekkan 96 chars, turn disembunyikan sampai akhir)
- D16: "My agent reset my password 6 times, then emailed me the new one —
  to the account it just locked." Skor 132 (44/44/44 unanimous).
- vs TR-R5: 11-1 MENANG; vs TR-R3: 2-8 KALAH; vs TR-R1: 0-11 KALAH
- Mini-Swiss: 13-16, win rate 0.448 (gagal); judge_low 0.204 (gagal)
- Hipotesis "pendek + turn tersembunyi" TERBANTAH: D16 lebih buruk dari D3
  di semua kaki. Gap ke R1/R3 bukan panjang — R1/R3 memang line luar biasa
  kuat (reversal sempurna 68 chars).

## Head-to-head D3 vs v1 (best-of-5 x 3 model)
- D3 vs v1: 8-2 MENANG DECISIVE (sensenova 4-1, glm 4-1, Qwen 5 err).
- D3 jelas lebih kuat dari v1 — tapi itu syarat perlu, bukan cukup.
  G12 vs R3/R1 tetap gagal, maka rekomendasi tetap NO-SUBMIT / HOLD.

## Rekomendasi: NO-SUBMIT / HOLD
Tidak ada kandidat yang lolos G12 penuh. D3 paling dekat (menang R5 14-0,
swiss 0.811) tapi kalah R3 + R1 dan judge_low 0.371 < 0.42. Submit akan
membakar kuota (day 5/5, hard 39/40, made 1 — Force_Last menimpa v1 rank
216) untuk entri yang hampir pasti tidak masuk zona bayar (top 3).
Main.py menyimpan D3 sebagai Best Version So Far untuk iterasi berikut.

## Audit 5/5 (self-check)
1. Boilerplate: tidak ada template/AI boilerplate — line orisinal.
2. Schema: main.py stdlib-only, tulis entry.txt 123 chars (gate 1-280),
   deterministik 2 run byte-identik, multi-write MAKEFUN_OUTPUT_DIR +
   /output. Tanpa eval/exec/subprocess/network.
3. Top-rank alignment: dipelajari top rank reward (top 3) + korpus
   pemenang; G12 diadu langsung vs R5/R3/R1 — gagal, maka HOLD.
4. Originality: line fresh, bukan reword pemenang korpus / v1 / b318.
5. Platform safety: tidak ada klaim palsu, konten aman, no fee/social.
