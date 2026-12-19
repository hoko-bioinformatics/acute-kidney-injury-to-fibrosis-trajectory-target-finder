# acute-kidney-injury-to-fibrosis-trajectory-target-finder
Acute Kidney Injury to Fibrosis Trajectory Target Finder

Step 1

```
mkdir -p data/raw/GSE164647 && cd data/raw/GSE164647

# Fetch run accessions, sample titles, and direct FASTQ URLs for PRJNA691478
curl -s "https://ebi.ac.uk" \
  > prjna691478_runs.tsv

cat prjna691478_runs.tsv
```

Step 2
