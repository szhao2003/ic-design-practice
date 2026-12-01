const keywords = new Set(`module endmodule parameter localparam integer int logic wire reg bit input output
assign always always_ff always_comb always_latch begin end if else case casex casez endcase default
for genvar generate endgenerate typedef enum signed unsigned posedge negedge or function endfunction
automatic return initial task endtask time real repeat while forever wait`.split(/\s+/));

// Presentation only: every source character is retained, including whitespace.
// Comments and strings are consumed first so their contents are never retokenized.
const tokens = /\/\/[^\n]*|\/\*[\s\S]*?\*\/|"(?:\\[\s\S]|[^"\\])*"|(?:\d[\d_]*)?'[sS]?[bBoOdDhH][0-9a-fA-F_xXzZ?]+|'[01xXzZ]|\b\d[\d_]*\b|\$?[a-zA-Z_][\w$]*/g;

export function SystemVerilogCode({ source, className }: { source: string; className?: string }) {
  const parts = [];
  let offset = 0;
  for (const match of source.matchAll(tokens)) {
    const value = match[0];
    const start = match.index!;
    if (start > offset) parts.push(source.slice(offset, start));
    const kind = value.startsWith('//') || value.startsWith('/*') ? 'comment'
      : value.startsWith('"') ? 'string'
      : keywords.has(value) ? 'keyword'
      : value.startsWith('$') ? 'system'
      : /^[\d']/.test(value) ? 'number' : undefined;
    parts.push(kind ? <span className={`sv-${kind}`} key={start}>{value}</span> : value);
    offset = start + value.length;
  }
  parts.push(source.slice(offset));
  return <code className={className}>{parts}</code>;
}
