# acute-kidney-injury-to-fibrosis-trajectory-target-finder
Acute Kidney Injury to Fibrosis Trajectory Target Finder

Step 1

```
mkdir -p data/raw/GSE164647 && cd data/raw/GSE164647

# Fetch run accessions, sample titles, and direct FASTQ URLs for PRJNA691478
curl -s "https://www.ebi.ac.uk/ena/portal/api/filereport?accession=PRJNA691478&result=read_run&fields=run_accession,sample_title,fastq_ftp&format=tsv" \
  > prjna691478_runs.tsv

cat prjna691478_runs.tsv
```

Step 2

```
mkdir -p fastq && cd fastq

# Download FASTQ files from the fastq_ftp column (column 3) via HTTPS.
# -C - resumes a partial file; --retry-all-errors retries dropped transfers.
cut -f3 ../prjna691478_runs.tsv | tail -n +2 | tr ';' '\n' | grep -v '^$' | sed 's|^|https://|' | while read -r url; do
  curl -L -C - --retry 10 --retry-delay 5 --retry-all-errors -O "$url" || echo "FAILED: $url"
done
```

Step 3: resume an incomplete download

```
cd data/raw/GSE164647/fastq

# Expected sizes in bytes (from ENA filereport for PRJNA691478).
declare -A SIZE=( [SRR13415534]=17793077744 [SRR13415535]=13023395553 [SRR13415536]=12999248604 [SRR13415537]=14466923409 [SRR13415538]=14436084067 [SRR13415539]=17931596206 )

# Resume each partial file with -C -. Run one file per shell to get more speed.
for acc in SRR13415534 SRR13415535 SRR13415536 SRR13415537 SRR13415538 SRR13415539; do
  n="0${acc: -2}"
  url="https://ftp.sra.ebi.ac.uk/vol1/fastq/SRR134/$n/$acc/$acc.fastq.gz"
  cur=$(stat -c %s "$acc.fastq.gz" 2>/dev/null || echo 0)
  while [ "$cur" -lt "${SIZE[$acc]}" ]; do
    curl -L -C - --connect-timeout 30 --speed-time 120 --speed-limit 1000 --retry 50 --retry-delay 10 --retry-all-errors -s -S -o "$acc.fastq.gz" "$url"
    cur=$(stat -c %s "$acc.fastq.gz" 2>/dev/null || echo 0)
  done
done
```

Notes:

- An error page saved as `.fastq.gz` (a few hundred bytes) is not real data. Delete it before you resume.
- To run the files in parallel, start each `while` loop for one accession in its own terminal with `nohup` or `setsid`.

Step 4: check the files when the download ends

```
cd data/raw/GSE164647/fastq

# Check size, MD5 and gzip integrity. MD5 values come from the ENA filereport.
for f in *.fastq.gz; do
  echo "$f size=$(stat -c %s $f) md5=$(md5sum $f | cut -d' ' -f1)"
  gzip -t "$f" && echo "$f gzip=OK" || echo "$f gzip=BAD"
done
```

ENA MD5 values:

- SRR13415534: `54fd6dcab9947913928a895b96878bca`
- SRR13415535: `15f9fb0ea89a7be0ae3d4a39aca14f92`
- SRR13415536: `ec97aa2b46b732a499b48a771ad95ba3`
- SRR13415537: `f4e7095059bde1c92a5251961889e959`
- SRR13415538: `684ec13018dd8c16d74c1e32aaebb1bd`
- SRR13415539: `d99847d276cda342de251252e0e58ed7`

Step 5: repair a file with the right size but a wrong MD5

`gzip -t` fails when data inside the file is bad. If the size is right but the MD5 is wrong, download the file again (Step 3 does not help here). You can also repair only the bad parts: compare the file with the server in 16 MB chunks, and copy only the chunks that differ.

```
cd data/raw/GSE164647/fastq

ACC=SRR13415534
F=$ACC.fastq.gz
n="0${ACC: -2}"
URL="https://ftp.sra.ebi.ac.uk/vol1/fastq/SRR134/$n/$ACC/$ACC.fastq.gz"
LEN=17793077744   # expected size in bytes (from Step 3)
CH=16777216
W=6               # parallel workers
N=$(( (LEN + CH - 1) / CH ))
LOG=$ACC.repair.log
: > $LOG

worker() {
  id=$1
  tmp=/tmp/repair_${ACC}_$id.bin
  bad=0
  for ((i=id; i<N; i+=W)); do
    off=$(( i * CH ))
    end=$(( off + CH - 1 ))
    [ "$end" -ge "$LEN" ] && end=$(( LEN - 1 ))
    want=$(( end - off + 1 ))
    while :; do
      rm -f "$tmp"   # delete the old temp file, so a failed download cannot pass the size check
      curl -s --max-time 600 --connect-timeout 30 -r "$off-$end" "$URL" -o "$tmp"
      got=$(stat -c %s "$tmp" 2>/dev/null || echo 0)
      [ "$got" -eq "$want" ] && break
      sleep 3
    done
    a=$(md5sum < "$tmp" | cut -d' ' -f1)
    b=$(dd if="$F" iflag=skip_bytes,count_bytes skip=$off count=$want status=none 2>/dev/null | md5sum | cut -d' ' -f1)
    if [ "$a" != "$b" ]; then
      ok=0
      for t in 1 2 3; do
        dd if="$tmp" of="$F" bs=1M oflag=seek_bytes seek=$off conv=notrunc status=none
        c=$(dd if="$F" iflag=skip_bytes,count_bytes skip=$off count=$want status=none 2>/dev/null | md5sum | cut -d' ' -f1)
        if [ "$c" = "$a" ]; then ok=1; break; fi
        sleep 2
      done
      if [ "$ok" = 1 ]; then
        bad=$((bad+1))
        echo "$off PATCHED md5=$a $(date +%T)" >> $LOG
      else
        echo "$off WRITE_FAILED want=$a got=$c $(date +%T)" >> $LOG
      fi
    else
      echo "$off OK $(date +%T)" >> $LOG
    fi
    if (( i % 100 < W )); then echo "worker $id at chunk $i $(date +%T)" >> $LOG; fi
  done
  echo "worker $id done, patched=$bad $(date +%T)" >> $LOG
}

for w in $(seq 0 $((W-1))); do worker $w & done
wait
echo "ALL_CHUNKS_DONE $(date +%T)" >> $LOG
sync
echo "$ACC size=$(stat -c %s $F) md5=$(md5sum $F | cut -d' ' -f1)"
gzip -t "$F" && echo "$ACC gzip=OK" || echo "$ACC gzip=BAD"
```

Notes:

- Start the job in the background so it survives a closed terminal: `setsid nohup bash repair.sh > repair.out 2>&1 < /dev/null &`.
- This job reads or writes all 16 MB chunks from the server, so it can take 1 to 2 hours per file. It never changes a chunk that matches the server.
- Check the progress in `$ACC.repair.log`. It ends with `ALL_CHUNKS_DONE`, and `worker N done` lines show the patch count.
- The job does not write a result file. When it ends, check the file again with Step 4. The MD5 must match the ENA value.
