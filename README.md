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

# Download FASTQ files from the fastq_ftp column (column 3) via HTTPS
cut -f3 ../prjna691478_runs.tsv | tail -n +2 | tr ';' '\n' | grep -v '^$' | sed 's|^|https://|' | xargs -n 1 curl -O
```
