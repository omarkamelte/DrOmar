from .icons import ICONS
RULE="────────────────────────────────────────"
def frame(title,lines):
    # One visual anchor per panel. Preserve warnings, failures and rating choices.
    decorative=("👤 ","🪙 ","✅ ","📘 ","🧩 ","📊 ","⚙ ","⏱ ")
    def quiet(line):
        for symbol in decorative:
            if line.lstrip().startswith(symbol):
                n=len(line)-len(line.lstrip())
                return line[:n]+line[n+len(symbol):]
        return line
    return "\n".join([RULE,ICONS["brand"]+" DrOmar | "+title,*(quiet(line) for line in lines),RULE])

def render(text,mode="icons"):
    """Optional fixed ANSI styling; plain colored emoji are the default."""
    if mode!="ansi" or not text:return text
    from .colors import PALETTE
    import re
    safe="".join(c if c in "\n\t" or c.isprintable() else " " for c in text)
    by_icon={ICONS[k]:v for k,v in PALETTE.items() if k in ICONS}
    pattern="("+"|".join(re.escape(x) for x in by_icon)+")"
    def line(s):
        parts=re.split(pattern,s)
        for i in range(1,len(parts),2):
            color=by_icon[parts[i]]
            rgb=tuple(int(color[j:j+2],16) for j in (1,3,5))
            parts[i]="\x1b[38;2;%d;%d;%dm"%rgb+parts[i]
            parts[i+1]+="\x1b[0m"
        return "".join(parts)
    return "\n".join(line(s) for s in safe.split("\n"))
