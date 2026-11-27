"""Record wall-clock training time and peak GPU memory for a trainer run."""
import json
import time
from pathlib import Path

import torch


def train_and_record(trainer, output_dir: str, extra: dict | None = None):
    """Train (resuming from the latest checkpoint in output_dir if one exists), then save model + stats."""
    resume = any(Path(output_dir).glob("checkpoint-*"))
    torch.cuda.reset_peak_memory_stats()
    start = time.time()
    result = trainer.train(resume_from_checkpoint=True if resume else None)
    stats = {
        "train_seconds": time.time() - start,
        "peak_gpu_allocated_gb": torch.cuda.max_memory_allocated() / 1024**3,
        "peak_gpu_reserved_gb": torch.cuda.max_memory_reserved() / 1024**3,
        "global_steps": result.global_step,
        "train_loss": result.training_loss,
        # full fine-tuning: every weight is updated (no adapters, no frozen layers); recorded as evidence
        "total_params": sum(p.numel() for p in trainer.model.parameters()),
        "trainable_params": sum(p.numel() for p in trainer.model.parameters() if p.requires_grad),
        **(extra or {}),
    }
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    (Path(output_dir) / "train_stats.json").write_text(json.dumps(stats, indent=2))
    trainer.save_model(output_dir + "/final")
    trainer.processing_class.save_pretrained(output_dir + "/final")
    print("train stats:", stats)
    return stats
