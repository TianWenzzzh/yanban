export async function downloadResponse(response: Response, fallbackFilename: string): Promise<void> {
  if (!response.ok) throw new Error(`导出失败：HTTP ${response.status}`);
  const disposition = response.headers.get("Content-Disposition") || "";
  const filename = /filename="?([^";]+)"?/u.exec(disposition)?.[1] || fallbackFilename;
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
