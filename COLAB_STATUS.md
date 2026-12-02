# G16 Colab training and recovery status

## Evidence

The local [A2 handoff ZIP](G16_A2_handoff.zip) contains `dpo_training_record.json` and the completed policy adapter. The extracted policy is in `adapters/a2/`. SFT and historical recovery details come from the supplied handoff. The final Colab export supplies the SFT record and loss figure, all six A2 dev runs and four complete A2 secret runs. The recovery dataset is still unavailable.

## Recorded environment

| Package | Colab version |
| --- | --- |
| torch | `2.14.1+cu130` |
| transformers | `5.22.1` |
| peft | `0.21.2` |
| trl | `0.29.1` |
| bitsandbytes | `0.50.2` |
| accelerate | `1.15.0` |

## Completed SFT and DPO preparation

The handoff confirms G16 SFT of `Qwen/Qwen3-4B-Instruct-2507` at seed 13, with 1,851 provided training examples, a passed leakage check, two epochs, and 464 optimizer updates. The run saved `adapters/a1` and backed it up to `/content/drive/MyDrive/qanoonarena/G16_SFT_20261129_131729_UTC/adapter`. The [model card](MODEL_CARD.md) records the training time and losses.

DPO preparation created 1,851 preference pairs, comprising 1,664 citation pairs and 187 abstention pairs. The leakage check passed, and the reported check found zero identical chosen and rejected JSON answers. The starter construction uses a random wrong citation or an unsupported answer for the rejected response. Corrected reference scoring completed in 107.22506635983785 minutes, after dtype correction and token preprocessing. The preprocessing shortened 744 prompts with `keep_end` and preserved the chosen and rejected responses by further reducing the prompt allowance where needed. [Compatibility details](DEVIATIONS.md#dpo-compatibility-choices-used-in-colab)

## DPO settings and outcome

This table records the completed run from `dpo_training_record.json`. The failed attempt is documented below.

| Setting | Recorded value |
| --- | --- |
| Epochs | 1 |
| Learning rate / beta | `0.00005` / `0.1` |
| Per-device batch size / gradient accumulation | 1 / 8 |
| Precision | `fp16=True`, `bf16=False` |
| Gradient checkpointing | Enabled |
| Prompt cap / `max_length` | 1,792 / 2,048 tokens |
| Seed / save strategy | 13 / steps, every 25 updates, retaining 2 checkpoints |
| Reference | Frozen `ref` copy of the starting SFT adapter, with scores precomputed at batch size 1 |
| Activation saving | `torch.autograd.graph.save_on_cpu(pin_memory=False)`, with TRL activation offloading disabled |
| Completed optimizer updates | **232** |
| Elapsed training time / mean training loss | 361.1 minutes / 0.01178771 |
| Peak allocated GPU memory | 10.79 GiB |
| Final policy backup | `/content/drive/MyDrive/qanoonarena/G16_DPO_full_20261129_210715_UTC/adapter` |

The first attempt exhausted T4 VRAM. A retry encountered retained GPU allocations, which a session restart cleared. A later attempt completed reference scoring, then failed with `activation_offloading=True` in `activation_offloading.py`. After a CPU-memory warning, `unpack_tensor_with_streams` called `torch.as_strided` and hit a storage-out-of-bounds exception. The root cause remains unresolved. The recovered `trainer_state.json` for that attempt records `global_step=0`, `epoch=0`, and empty `log_history`.

## Recovery

| Destination | Reported path |
| --- | --- |
| Colab runtime | `/content/qanoonarena/DPO_recovery_20261129_194537_UTC` |
| Google Drive | `/content/drive/MyDrive/qanoonarena/DPO_recovery_20261129_194537_UTC` |

The reported inventory includes `reference_dataset/` with tokenized inputs and finite reference scores, `adapter_snapshots/` containing `default` and `ref`, plus `trainer_state.json`, `training_args.json`, and `recovery_info.json`. The reported dataset fingerprint is `d0dd00a6e0453956`. These files preserve the reference-scored data and adapter state for inspection and potential reuse. A complete optimizer checkpoint would require additional state.

The completed DPO record points to this recovery path and lists fingerprint `a85f9668e2a3c3ce`. The fingerprint discrepancy and dataset identity remain unresolved. Verification requires the saved data and records of any transformations.

## One-update diagnostic

The user reports that a PyTorch `save_on_cpu` diagnostic passed one optimizer update. The loss was `0.692483`, the adapter probe changed, parameters were finite, and peak allocated VRAM was 10.54 GiB. The one-update result belongs to the diagnostic.


## Final exported Colab evaluations

| Variant | Dev seed 13 | Dev seed 42 | Dev seed 2026 | Validated secret seeds |
| --- | ---: | ---: | ---: | --- |
| M0+A2 | 47.13 | 45.72 | 46.62 | 13, 42, 2026 |
| R1 M1+A2 | 48.14 | 47.44 | 49.12 | 13 |

Exact input coverage, trace validation and hashes were checked locally. The R1 M1+A2 seed-42 secret snapshot logs 364/371 with no final manifest or predictions. Seed 2026 has no final outputs. The separate interrupted R1 M1+A0 seed-13 export has 5,437 syntactically valid trace rows and no final manifest or predictions. Secret answers are unscored.

The exported SFT log ends at step 464, epoch 2, with mean loss 0.20033724 and 224.4 minutes. The final DPO log confirms 232 updates, 361.1 minutes and mean loss 0.01178771. Fingerprints remain unresolved. Colab's recorded adapter directory hash 35c72ed4773d matches the local policy when the fixed algorithm uses the original POSIX filename order.
