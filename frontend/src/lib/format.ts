const brlFormatter = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const pctFormatter = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatBRL(value: number | undefined | null): string {
  return brlFormatter.format(Number.isFinite(value) ? Number(value) : 0);
}

export function formatPct(value: number | undefined | null): string {
  return `${pctFormatter.format(Number.isFinite(value) ? Number(value) : 0)}%`;
}

export function downloadTextFile(content: string, filename: string, mime = "application/xml;charset=utf-8"): void {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
