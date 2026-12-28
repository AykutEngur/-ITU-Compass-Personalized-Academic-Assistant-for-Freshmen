# ITU Compass · Local demonstration

ISE304 · ITU Compass Group · 28 December 2026

## Start the application

Extract the archive. From its root run **bash run-demo.sh** with Python 3.12, Node.js 22, npm and curl installed. Reserve ports 3000 and 8000. The first run downloads dependencies and a checksum-verified official PDF. Start Ollama first and install llama3.1:8b with **ollama pull llama3.1:8b**. The script detects it locally, enables structured evidence selection and warms the model. Without a model, relevant questions return the service notice and source links. No university password is needed.

Open [localhost:3000/login](http://localhost:3000/login). Sign in as can@demo.itucompass.dev with Demo12345. Use elif@demo.itucompass.dev with the same password for an empty profile. The launcher creates a private administrator password in .demo/secrets for admin@itucompass.dev. Keep that file on the host. Press Ctrl+C to stop. Run from the same directory to retain your data.

## Four-minute walkthrough

1. **Dashboard, 30 seconds.** Show the example transcript and upcoming events. Open one calendar source to verify its dates.
2. **Assistant, 60 seconds.** Ask “Staj yapabilmek için en az kaç krediyi tamamlamış olmalıyım?” Inspect the source text and open Article 10 on PDF page 3. Ask “Yemekhane menüsü nedir?” to demonstrate refusal.
3. **Planner, 60 seconds.** Check ISE 401. Mark ISE 304 as passed with CC and run the scenario. Save it, reopen it from Dashboard and verify that the stored transcript is unchanged.
4. **Graduation, 30 seconds.** Explain the 97/151 teaching example. For an independent test use Elif, choose SBL and 2024, and check MTH 102 before and after recording MTH 101 with DD.
5. **Supervisors, 30 seconds.** Search robotics. Open the official research profile and read the advisory notice.
6. **Administration, 30 seconds.** Sign in separately and inspect document versions, calendar entries and curriculum validation. Do not modify the reference data during the presentation.

## Source boundaries

The [SBL curriculum](https://www.sis.itu.edu.tr/TR/ogrenci/lisans/ders-planlari/plan/SBL/201910.html) covers ITU semesters 1, 2, 5 and 6 for the post-fall-2018 plan. The local snapshot covers entry years 2019–2026. The 62 credits comprise 56 compulsory credits and two three-credit electives. Two non-credit seminars also require completion. The tracker excludes partner terms, external equivalencies, transfer decisions and university graduation approval. The modelled MTH 102 prerequisite uses the in-plan MTH 101 alternative. Consult the [prerequisite catalogue](https://www.sis.itu.edu.tr/TR/ogrenci/lisans/onsartlar/onsartlar.php) for other equivalents.

The [undergraduate calendar](https://www.takvim.sis.itu.edu.tr/AkademikTakvim/TR/akademik-takvim/index.php?takvimadi=15&taslak=856&akademikyil=854) supplies 13 selected events. The [regulation](https://www.sis.itu.edu.tr/TR/mevzuat/lisans-yonetmelik.php) is linked for direct consultation. Chat indexes the internship directive, 86 articles across three regulations and 71 calendar events. Graduation shows the Binghamton outline and a separate scheduling example. Course listings alone confer no credit. The [assessment form](evidence/review.csv) reserves manual ratings for actual participants. No human ratings, hosted release or Safari certification are claimed.
