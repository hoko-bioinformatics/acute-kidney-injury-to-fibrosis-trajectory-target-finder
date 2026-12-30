import scanpy as sc
import numpy as np

adata = sc.read_h5ad("GSE164647.h5ad")

# Ensure gene symbols are the index (adjust 'FeatureNames' if needed)
if "FeatureNames" in adata.var.columns:
    adata.var_names = adata.var["FeatureNames"].astype(str)
    adata.var_names_make_unique()

# 1. Standard Scanpy Preprocessing on raw integer counts
adata.layers["counts"] = adata.X.copy()
sc.pp.filter_genes(adata, min_cells=10)
sc.pp.normalize_total(adata, target_sum=1e4)
sc.pp.log1p(adata)
sc.pp.highly_variable_genes(adata, n_top_genes=2000)

# 2. Dimensionality Reduction & Diffusion Map
sc.tl.pca(adata)
sc.pp.neighbors(adata, n_neighbors=15, n_pcs=30)
sc.tl.umap(adata)
sc.tl.diffmap(adata)

# 3. Subset to Proximal Tubule / Injury-Repair lineage (update label after Step 1)
# Example: pt = adata[adata.obs['cell'].str.contains('PT|Proximal', case=False, na=False)].copy()
pt = adata.copy() # Replace with your proximal tubule subset

# Recompute neighbors & diffmap on the isolated lineage
sc.pp.neighbors(pt, n_neighbors=15, n_pcs=20)
sc.tl.diffmap(pt)

# 4. Set Root Cell (Healthy Control cell with highest LRP2 expression)
# Update 'Control' to match your exact label in adata.obs['Comparison']
control_mask = pt.obs["Comparison"].astype(str).str.contains("Control|Veh|Untreated", case=False)
if "LRP2" in pt.var_names and control_mask.any():
    lrp2_expr = pt[control_mask, "LRP2"].X.toarray().ravel()
    best_control_cell = pt.obs_names[control_mask][np.argmax(lrp2_expr)]
    pt.uns["iroot"] = np.flatnonzero(pt.obs_names == best_control_cell)[0]
else:
    pt.uns["iroot"] = 0

# 5. Compute Diffusion Pseudotime (DPT)
sc.tl.dpt(pt)

# 6. Plot UMAP colored by condition, original transition labels, and pseudotime
sc.pl.umap(
    pt,
    color=["Comparison", "cell", "transition", "dpt_pseudotime"],
    save="_aki_fibrosis_trajectory.png"
)
