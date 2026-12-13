from .icons import ICONS
RULE="🔹━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━🔹"
def frame(title,lines):
    return "\n".join([RULE,ICONS["brand"]+" DrOmar | "+title,*lines,RULE])
