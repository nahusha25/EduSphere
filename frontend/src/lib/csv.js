function csvCell(value) {
  let text = String(value ?? '')
  // Stop spreadsheet apps from running text such as "=cmd()" as a formula
  if (typeof value !== 'number' && /^[=+\-@\t\r]/.test(text)) text = `'${text}`
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

/** columns: [[header, key], ...] */
export function downloadCsv(filename, columns, rows) {
  const lines = [
    columns.map(([header]) => csvCell(header)),
    ...rows.map((row) => columns.map(([, key]) => csvCell(row[key]))),
  ].map((cells) => cells.join(','))
  // The BOM makes Excel read names with accents or Indic scripts correctly
  const blob = new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}
