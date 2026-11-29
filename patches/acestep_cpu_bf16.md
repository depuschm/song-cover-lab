# ACE-Step: allow bf16 on CPU (fp32 needs ~10 GB)
File: acestep/core/generation/handler/init_service_orchestrator.py (around line 101).
Replace the CPU dtype choice with:

            else:
                self.dtype = (
                    torch.bfloat16
                    if resolved_device == "xpu" or os.environ.get("ACESTEP_CPU_BF16") == "1"
                    else torch.float32
                )

run_band.py sets ACESTEP_CPU_BF16=1.
