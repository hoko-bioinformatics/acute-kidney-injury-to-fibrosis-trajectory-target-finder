from cloupe import Cloupe
import numpy as np
import scanpy as sc

# Load the uncompressed .cloupe file
c = Cloupe("data/processed/GSE164647/GSE164647.cloupe", load_csr=True)

# 2. Export to a Scanpy .h5ad file (saves in the same folder with .h5ad extension)
c.to_anndata()

# 3. Load the generated .h5ad file into Scanpy and inspect it
adata = sc.read_h5ad("GSE164647.h5ad")

sample_vals = adata.X[:10, :10].toarray() if hasattr(adata.X, "toarray") else adata.X[:10, :10]
print("Shape (cells x genes):", adata.shape)
print("Raw integer counts:", np.all(np.equal(np.mod(sample_vals, 1), 0)))
print("Metadata columns:", adata.obs.columns.tolist())