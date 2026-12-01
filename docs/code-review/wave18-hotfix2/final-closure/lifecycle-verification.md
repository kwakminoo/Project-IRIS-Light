# Functional lifecycle verification

2026-12-01 KST, Windows/Python 3.13.7, local isolated synthetic profile and current source fingerprint `final-source-fingerprint.json`.

| Cohort | Command | Initial failure | Post-fix actual result | Raw evidence |
| --- | --- | --- | --- | --- |
| IDE first baseline | `.venv\Scripts\python.exe -m iris.ui._check_fpr_product_gui ide` | Nine IDE actions succeeded; `0xC0000409` on Qt thread destruction | History embed cancellation/close deferral added | `ide-qt-message.log`, `ide-threads.log` |
| IDE first ten repeats | Same command ×10 after first fix | 10/10 nine functions, 7/10 exit 0; three `0xC0000005` | Phase trace found unjoined model HTTP probe | `ide-final-1..10.log`, `ide-final-results.json`, `ide-phase-1..4.log` |
| IDE second ten repeats | Same command ×10 after model-thread ownership fix | Prior three AVs retained | **10/10** nine functions, **10/10 exit 0** | `ide-postfix-1..10.log`, `ide-postfix-results.json` |
| IDE after shared pending-close edit | Same command ×10 | 10/10 nine functions, 9/10 exit 0; one post-destroy `sip` AV | Reproduced again with faulthandler and a real Qt loop | `ide-closure-1..10.log`, `ide-fault-more-1..10.log`, `ide-real-loop.log` |
| IDE final real Qt event loop | `.venv\Scripts\python.exe .tmp/wave18-hotfix2/final-closure/ide_real_loop_cleanup_probe.py ide` ×10, isolated profile and `PYTHONPATH` | Prior copied real-loop script exited `0xC0000005` after nine functions | **10/10** nine functions, **10/10 exit 0** after QObject/Python reference cleanup | `ide-real-loop-final-1..10.log`, `ide-real-loop-final-results.json` |
| IDE final-source repeat | Same real Qt event-loop script ×10 after the later Gateway/Routine/Context source edits | Earlier cohort belonged to an older fingerprint | **10/10** nine functions, **10/10 exit 0** | `ide-real-loop-ultimate-1..10.log`, `ide-real-loop-ultimate-results.json` |
| Process approval close | `.venv\Scripts\python.exe -m iris.ui._check_fpr_product_gui process` | Earlier product path unverified for new card | First post-change Run/Skip/pending close exit 0 | Terminal output in this session; `process-postfix-*.log` for repeats |

OCR shutdown and Browser navigation each exited 0 in three representative post-close runs (`other-lifecycle-results.json`). Process initially failed 3/3 after worker-close deferral because the check required immediate `close()` acceptance; the pending card now cancels on close request and the check waits for actual hide, then Process passed 3/3 (`process-fixed-results.json`).

The IDE GUI smoke uses a real `MainWindow` and isolated IDE workspace with nine actual operations, including terminal work, then requests close. It does not use human card clicks for IDE approvals. The process scenario does click the visible Shell Box and verifies denial, one-use approval and pending-close cancellation. Other affected representative scenario repeats are recorded in `other-lifecycle-results.json`; see `full-regression-results.md` for the final aggregate. No user-owned process was killed.
