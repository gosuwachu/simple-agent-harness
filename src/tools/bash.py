import asyncio
import os
import tempfile
from pathlib import Path

from .base import BaseTool, ToolResult


class BashTool(BaseTool):
    name = "bash"
    description = "Execute a bash command"

    async def execute(self, command: str, timeout: int | None = None) -> ToolResult:
        # Use temp file for capturing full output if truncated
        temp_file = None

        try:
            # Prepare environment
            env = os.environ.copy()
            env["COLUMNS"] = "120"  # Prevent weird line wrapping

            # Run command
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.cwd,
                env=env,
            )

            stdout_chunks = []
            stderr_chunks = []
            total_bytes = 0
            max_bytes = 100 * 1024  # 100KB
            max_lines = 1000

            async def read_stream(stream, chunks_list):
                nonlocal total_bytes
                while True:
                    line = await stream.readline()
                    if not line:
                        break
                    chunks_list.append(line)
                    total_bytes += len(line)

            try:
                if timeout:
                    await asyncio.wait_for(
                        asyncio.gather(
                            read_stream(proc.stdout, stdout_chunks),
                            read_stream(proc.stderr, stderr_chunks),
                        ),
                        timeout=timeout,
                    )
                else:
                    await asyncio.gather(
                        read_stream(proc.stdout, stdout_chunks),
                        read_stream(proc.stderr, stderr_chunks),
                    )
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()
                output = b"".join(stdout_chunks + stderr_chunks).decode("utf-8", errors="replace")
                return ToolResult(
                    content=f"Command timed out after {timeout} seconds\n\n{output}",
                    is_error=True,
                )

            await proc.wait()

            stdout = b"".join(stdout_chunks).decode("utf-8", errors="replace")
            stderr = b"".join(stderr_chunks).decode("utf-8", errors="replace")

            # Combine output
            output_parts = []
            if stdout:
                output_parts.append(stdout)
            if stderr:
                output_parts.append(stderr)
            output = "\n".join(output_parts)

            # Save full output to temp file if large
            if len(output.encode("utf-8")) > max_bytes or output.count("\n") > max_lines:
                temp_file = tempfile.NamedTemporaryFile(
                    mode="w", suffix=".txt", delete=False, prefix="agent-bash-"
                )
                temp_file.write(output)
                temp_file.close()

            # Truncate output
            truncated_output, truncation_details = self.truncate_output(output, max_bytes, max_lines)

            if temp_file and truncation_details:
                truncated_output += f"\n\n[Full output saved to: {temp_file.name}]"

            is_error = proc.returncode != 0 and proc.returncode is not None

            if is_error:
                truncated_output += f"\n\n[Command exited with code {proc.returncode}]"

            return ToolResult(
                content=truncated_output,
                is_error=is_error,
                details={**truncation_details, "full_output_path": temp_file.name} if temp_file and truncation_details else truncation_details,
            )

        except Exception as e:
            return ToolResult(
                content=f"Error executing command: {str(e)}",
                is_error=True,
            )