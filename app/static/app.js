// CLV Tracker — small UX helpers
document.addEventListener('DOMContentLoaded', () => {
  // Auto-accept American odds format: strip spaces, ensure + for positive
  document.querySelectorAll('input[name="line_received"], input[name="closing_line"]').forEach(inp => {
    inp.addEventListener('blur', () => {
      let v = inp.value.trim();
      if (!v) return;
      // Allow pure number; sign-prefix if missing
      if (/^\d+$/.test(v)) v = '+' + v;
      if (/^-\d+$/.test(v) === false && /^\+\d+$/.test(v) === false) {
        // Try to coerce
      }
      inp.value = v;
    });
  });
});
