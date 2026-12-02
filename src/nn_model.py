"""PyTorch ViralNetV2 architecture definition matching MonyongBerak77.ipynb."""

import torch
import torch.nn as nn


class ResTabularBlock(nn.Module):
    """Residual block with LayerNorm and SiLU for tabular/multimodal fusion."""

    def __init__(self, dim: int, dropout: float = 0.35):
        super().__init__()
        self.block = nn.Sequential(
            nn.Linear(dim, dim),
            nn.LayerNorm(dim),
            nn.SiLU(),
            nn.Dropout(dropout),
            nn.Linear(dim, dim),
            nn.LayerNorm(dim),
        )
        self.act = nn.SiLU()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.act(x + self.block(x))


class ViralNetV2(nn.Module):
    """Dual-IDF Sequence + Categorical Embedding + Tabular Residual Network."""

    def __init__(
        self,
        seq_vocab_sizes: dict[str, int],
        cat_vocab_sizes: list[int],
        num_features: int,
        n_cont: int,
        init_bias: float = -4.72,
    ):
        super().__init__()
        self.n_cont = n_cont
        self.emb_themes = nn.EmbeddingBag(
            seq_vocab_sizes["themes"], 32, mode="sum", padding_idx=0, max_norm=1.0
        )
        self.emb_slug = nn.EmbeddingBag(
            seq_vocab_sizes["slug"], 24, mode="sum", padding_idx=0, max_norm=1.0
        )
        self.seq_drop = nn.Dropout(0.40)

        self.cat_embs = nn.ModuleList()
        total_cat_dim = 0
        for v_size in cat_vocab_sizes:
            e_dim = min(12, max(4, (v_size + 1) // 2))
            self.cat_embs.append(
                nn.Embedding(v_size, e_dim, padding_idx=0, max_norm=1.0)
            )
            total_cat_dim += e_dim
        self.cat_drop = nn.Dropout(0.30)

        self.num_proj = nn.Sequential(
            nn.Linear(num_features, 64),
            nn.LayerNorm(64),
            nn.SiLU(),
            nn.Dropout(0.20),
        )

        fusion_dim = (32 + 24) + total_cat_dim + 64
        self.input_norm = nn.LayerNorm(fusion_dim)
        self.fc_in = nn.Sequential(
            nn.Linear(fusion_dim, 192),
            nn.LayerNorm(192),
            nn.SiLU(),
            nn.Dropout(0.35),
        )
        self.res_block = ResTabularBlock(192, dropout=0.35)
        self.head = nn.Linear(192, 1)
        nn.init.constant_(self.head.bias, init_bias)

    def forward(
        self,
        themes_ids: torch.Tensor,
        themes_wts: torch.Tensor,
        slug_ids: torch.Tensor,
        slug_wts: torch.Tensor,
        cats: torch.Tensor,
        nums: torch.Tensor,
    ) -> torch.Tensor:
        h_th = self.emb_themes(themes_ids, per_sample_weights=themes_wts)
        h_sl = self.emb_slug(slug_ids, per_sample_weights=slug_wts)
        h_seq = self.seq_drop(torch.cat([h_th, h_sl], dim=1))
        h_cat = self.cat_drop(
            torch.cat(
                [emb(cats[:, i]) for i, emb in enumerate(self.cat_embs)], dim=1
            )
        )
        nums_safe = torch.cat(
            [torch.clamp(nums[:, : self.n_cont], -10.0, 10.0), nums[:, self.n_cont :]],
            dim=1,
        )
        h_num = self.num_proj(nums_safe)
        h = self.input_norm(torch.cat([h_seq, h_cat, h_num], dim=1))
        h = self.fc_in(h)
        h = self.res_block(h)
        return self.head(h).squeeze(-1)
