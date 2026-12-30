cd data/raw/GSE164647/fastq

# Check your exact SRR filenames first
ls -lh *.fastq.gz

for f in *.fastq.gz; do
  base="${f%.fastq.gz}"
  mv "$f" "${base}_S1_L001_R2_001.fastq.gz"
done

cd -
