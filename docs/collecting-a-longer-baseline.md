# Collecting a longer baseline

The detector learns what is normal from the first 80% of the log. A fresh VM
mostly produces boot work and housekeeping, so a pair that is only infrequent
looks exactly like a pair that is new. A few days of ordinary use fixes that:
the ordinary-but-rare pairs land in the baseline, and what is left in the test
part is genuinely unusual.

## Check auditd is still recording

    sudo systemctl status auditd --no-pager
    sudo auditctl -l

The second command lists the loaded rules. The execve rules with key
`proc_exec` should be there, along with the file rules. If the list is empty,
put the repo's rule file back and reload:

    sudo cp config/provenance.rules /etc/audit/rules.d/provenance.rules
    sudo augenrules --load

## Check the disk can take it

    sudo grep -E '^(max_log_file|num_logs|space_left|space_left_action|admin_space_left_action)' /etc/audit/auditd.conf
    df -h /var/log
    du -sh /var/log/audit

`max_log_file` is the size in MB of one log file and `num_logs` is how many are
kept, so together they cap what auditd will use. `space_left_action` is what
happens when the disk runs low; if it says `halt`, a full disk stops the
machine, so keep an eye on `df`.

## Work out the cost of a day

    ls -lh data/proc_exec_sample.txt
    sudo ausearch -k proc_exec -i | wc -l

The sample you already have is roughly a day of your own use, so its size is a
fair estimate of a day at the same level of activity. Divide the size by the
event count if you want bytes per event.

## Use the machine normally for a few days

Log in, browse, run `apt update`, use git, write code, open documents. Every
ordinary thing you do adds ordinary pairs to the baseline. Two or three days
changes the result; a week is better.

## Export the whole period

    date '+%x'

That prints the date format your locale expects. Then export, putting your
first day in that format:

    sudo ausearch -k proc_exec -i -ts 12/11/2026 00:00:00 > data/proc_exec_multiday.txt

Pass the start date explicitly so the export covers exactly the days you want.
Then check what came out:

    head -1 data/proc_exec_multiday.txt
    tail -1 data/proc_exec_multiday.txt
    wc -l data/proc_exec_multiday.txt

The first and last lines are the oldest and newest events, so you can see the
period you actually captured.

## Point the scripts at it

The scripts read `data/proc_exec_sample.txt`. Keep the old one and swap the new
file in:

    mv data/proc_exec_sample.txt data/proc_exec_oneday.txt
    mv data/proc_exec_multiday.txt data/proc_exec_sample.txt

`data/` is ignored by git, so neither file goes to GitHub.
