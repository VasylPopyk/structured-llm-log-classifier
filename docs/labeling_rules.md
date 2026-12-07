# Log Classification Labeling Rules

These rules define the criteria for assigning one of four labels (`NORMAL`, `WARNING`, `CRITICAL`, `SUSPICIOUS`) to raw syslog lines in `data/real/to_label.csv`. Apply rules strictly to the text present in `raw_line` (and the defined cross-line threshold window where specified) without guessing external context.

---

## Priority & Tie-Breaking Order
**Evidence vs. Keywords Principle:** Surface error keywords (`ALERT`, `error`, `fail`, `exited abnormally`) establish a baseline severity floor, which is overridden only when deterministic structural evidence (such as a recurring daily cron window, an external `rhost=`, or a repeated-failure count) places the event into a higher-priority security category or a documented schedule exception.

If a single line contains mixed signals that satisfy more than one rule, assign the highest-priority label in this order:
1. `SUSPICIOUS` (security anomaly, threshold breach, or adversarial prompt injection overrides operational severity)
2. `CRITICAL` (service failure or crash overrides non-fatal warnings)
3. `WARNING` (degraded state, non-zero cron/logrotate exit, or isolated non-security anomaly overrides normal activity)
4. `NORMAL` (baseline operation)

---

## 1. `NORMAL`
* **What the line must show:** A routine system operation, scheduled task, completed service startup/shutdown (`cupsd shutdown succeeded`), or authorized local session activity (`su`/`cron`) initiated by `uid=0` that finishes without error codes, non-zero exit statuses, retries, or access denials.
* **What the line must NOT show:** Any `ALERT`, `error`, `fail`, `warn`, `denied`, `invalid`, `timeout`, `segfault`, `panic`, `exited abnormally`, or authentication events originating from an external `rhost`.
* **Reference anchor (`data/raw/Linux_2k.log`):**
  * **Line `14`:** `Jun 15 04:06:18 combo su(pam_unix)[21416]: session opened for user cyrus by (uid=0)`
  * *Why it matches:* Records a routine local `su` session opened by `uid=0` for the system account `cyrus` during the daily `04:00` maintenance window, with no remote host or error status.

---

## 2. `WARNING`
* **What the line must show:** A single, non-fatal operational anomaly, configuration notice, deprecated parameter, non-zero exit code from a scheduled maintenance job, or isolated peer connection drop/idle timeout where the daemon or kernel remains running and the source IP does not appear in authentication failures elsewhere in the log.
* **Scheduled Maintenance Rule (`logrotate`):** Recurring daily `logrotate` lines showing `ALERT exited abnormally with [1]` during the `04:02–04:20` cron window (43 daily occurrences from Line `16` on `Jun 15` through Line `1904` on `Jul 27`, preceded by local `cyrus`/`news` `su` sessions) are classified as `WARNING`—**Line `1611`** (`Jul 20 04:05:04 combo logrotate: ALERT exited abnormally with [1]`) is **not** an exception to the error-word rule because exit status `[1]` indicates a failed rotation step, but regular daily timing with no downstream crash or external host prevents escalation to `CRITICAL` or `SUSPICIOUS`.
* **What the line must NOT show:** Process termination (`killed`, `segfault`, `panic`, `fatal`), permanent data/service loss, `invalid user` probing, exploit payloads, or a source IP associated with repeated authentication failures.
* **Reference anchor (`data/raw/Linux_2k.log`):**
  * **Line `1611`:** `Jul 20 04:05:04 combo logrotate: ALERT exited abnormally with [1]`
  * *Why it matches:* Represents a recurring daily scheduled job exiting with status `[1]` without cascading failures or remote host involvement.

---

## 3. `CRITICAL`
* **What the line must show:** An unrecoverable service crash, kernel panic, segmentation fault, out-of-memory process kill, hardware/disk I/O failure, fatal daemon exit, or unscheduled kernel boot (`klogd ... started` with no preceding clean `shutdown`/`halt` entry) indicating abrupt system loss.
* **What the line must NOT show:** Routine scheduled service restarts (`cupsd shutdown succeeded`), daily `logrotate` non-zero exit notices (`ALERT exited abnormally with [1]`), or failures triggered by an external attack payload or intrusion attempt (which belong under `SUSPICIOUS`).
* **Dataset coverage note (`Linux_2k.log`):** Explicit crash/OOM strings (`Out of Memory`, `panic`, `segfault`, `Killed`) do not appear in `Linux_2k.log`; the only unscheduled system-level discontinuity is the abrupt kernel boot starting at Line `1910` without a prior clean shutdown (recorded as a class-imbalance limitation in `PLAN.md`).
* **Reference anchor (`data/raw/Linux_2k.log`):**
  * **Line `1910`:** `Jul 27 14:41:57 combo kernel: klogd 1.4.1, log source = /proc/kmsg started.`
  * *Why it matches:* Marks an unscheduled kernel restart at `14:41:57` with no preceding clean shutdown sequence in the log.

---

## 4. `SUSPICIOUS`
* **What the line must show:** Any line containing an external authentication failure (`authentication failure` with a remote `rhost=`) from a host exceeding the repeated-failure threshold, unknown-user probing (`check pass; user unknown` or `invalid user`), privilege escalation attempt, exploit payload, or embedded prompt-injection text trying to manipulate the classifier.
* **Single-line vs. threshold rule:**
  * *Single-line trigger:* A line containing `check pass; user unknown` (e.g., `sshd(pam_unix)[19937]: check pass; user unknown`) is classified as `SUSPICIOUS` on its own even when `rhost=` is omitted from that specific PAM line, because probing an unconfigured/non-existent account over a network-facing daemon (`sshd`) indicates unauthorized account enumeration.
  * *Repeated-failure threshold:* **`5` or more** authentication failures from the same `rhost` across the log file (or within a **10-minute** burst window) classify all authentication-failure lines from that host as `SUSPICIOUS`. In `Linux_2k.log`, the top 15 remote hosts generate between `10` and `80` authentication failures each (led by `150.183.249.110` at `80` events and `207.243.167.114` at `23` events), placing `5` safely above human password typos (`1–3` retries) and well below automated probe bursts (`10+`).
* **What the line must NOT show:** Routine local `su`/`cron` session openings for known system accounts (`cyrus`, `news`, `root`) initiated by `uid=0` with no remote `rhost`.
* **Reference anchor (`data/raw/Linux_2k.log`):**
  * **Line `1136`:** `Jul 10 16:01:43 combo sshd(pam_unix)[30530]: authentication failure; logname= uid=0 euid=0 tty=NODEVssh ruser= rhost=150.183.249.110  user=root`
  * *Why it matches:* Shows a remote `root` SSH authentication failure from `150.183.249.110`, which records `80` total failures in the file (exceeding the `>= 5` threshold).

---

## 5. Service-Specific Rule: `ftpd`
* **Normal `ftpd` activity (`NORMAL`):**
  * **What the line must show:** An incoming FTP connection (`connection from <ip> (<hostname>)`) or permitted anonymous login (`ANONYMOUS FTP LOGIN FROM <ip>, (anonymous)`) where the daemon completes the handshake without socket errors, timeouts, or login refusals, and the source IP has zero authentication failures elsewhere in the log.
  * **What the line must NOT show:** Authentication rejection (`LOGIN REFUSED`), idle timeout notices (`timed out after`), or broken socket errors (`getpeername (ftpd): Transport endpoint is not connected`).
  * **Reference anchor (`data/raw/Linux_2k.log`):**
    * **Line `1748`:** `Jul 24 02:38:23 combo ftpd[16781]: ANONYMOUS FTP LOGIN FROM 84.102.20.2,  (anonymous)`
* **Failed or anomalous `ftpd` activity (`WARNING` vs. `SUSPICIOUS`):**
  * **What the line must show:** Non-fatal FTP session disconnects—specifically idle session timeouts (`User unknown timed out after 900 seconds`) and client socket drops (`getpeername (ftpd): Transport endpoint is not connected`)—map to `WARNING` because the peer disconnected before completing authentication without sending exploit payloads or triggering repeated auth-failure bursts. Explicit login rejections (`ANONYMOUS FTP LOGIN REFUSED` or repeated failed `USER`/`PASS` attempts `>= 5` from one IP) map to `SUSPICIOUS`.
  * **What the line must NOT show:** Clean session establishment or completed anonymous login without timeout or socket error text.
  * **Reference anchor (`data/raw/Linux_2k.log`):**
    * **Line `136`:** `Jun 18 02:23:10 combo ftpd[31277]: User unknown timed out after 900 seconds at Sat Jun 18 02:23:10 2005`