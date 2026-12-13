"""Bounded arithmetic DSL. Never eval, exec, import user code or open files."""
import ast
import math
import operator
import re

LIMIT=1e100
ID=re.compile(r"^[a-z][a-z0-9-]{1,63}$")
VAR=re.compile(r"^[a-z][a-z0-9_]{0,31}$")
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
def number(v):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or abs(v)>LIMIT or not math.isfinite(v):
        raise ValueError("Expected finite bounded number")
    return v
def power(a,b):
    if abs(b)>1000 or (abs(a)>1 and b>100): raise ValueError("Exponent out of bounds")
    return a**b
def comb(n,k):
    if int(n)!=n or int(k)!=k or not 0<=k<=n<=200: raise ValueError("comb bounds: 0 <= k <= n <= 200")
    return math.comb(int(n),int(k))
FUNCS={"sqrt":(1,math.sqrt),"abs":(1,abs),"min":(2,min),"max":(2,max),"comb":(2,comb),"pow":(2,power)}
def tree(expression,variables):
    if not isinstance(expression,str) or not 1<=len(expression)<=512: raise ValueError("Expression too long or empty")
    try: root=ast.parse(expression,mode="eval")
    except SyntaxError as exc: raise ValueError("Invalid expression") from exc
    if len(list(ast.walk(root)))>100: raise ValueError("Expression too complex")
    def validate(node,depth=0):
        if depth>16: raise ValueError("Expression too deep")
        if isinstance(node,ast.Constant): number(node.value)
        elif isinstance(node,ast.Name) and node.id in variables: pass
        elif isinstance(node,ast.BinOp) and type(node.op) in (*OPS,ast.Pow):
            validate(node.left,depth+1);validate(node.right,depth+1)
        elif isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)): validate(node.operand,depth+1)
        elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in FUNCS and not node.keywords and len(node.args)==FUNCS[node.func.id][0]:
            for a in node.args: validate(a,depth+1)
        else: raise ValueError("Unsupported expression syntax")
    validate(root.body)
    return root.body

def calculate(spec,values):
    variables=spec["variables"]
    if not isinstance(values,dict) or set(values)!=set(variables): raise ValueError("Supply exactly the declared variables")
    values={k:number(v) for k,v in values.items()}
    root=tree(spec["expression"],variables)
    def go(n):
        if isinstance(n,ast.Constant): return number(n.value)
        if isinstance(n,ast.Name): return values[n.id]
        if isinstance(n,ast.UnaryOp): return number((-1 if isinstance(n.op,ast.USub) else 1)*go(n.operand))
        if isinstance(n,ast.BinOp):
            a,b=go(n.left),go(n.right)
            return number(power(a,b) if isinstance(n.op,ast.Pow) else OPS[type(n.op)](a,b))
        if isinstance(n,ast.Call): return number(FUNCS[n.func.id][1](*(go(a) for a in n.args)))
        raise ValueError("Unsupported expression")
    try: return go(root)
    except (ArithmeticError,TypeError,OverflowError) as exc: raise ValueError("Arithmetic domain or range error") from exc

def validate_formula(spec):
    variables=spec.get("variables")
    if not isinstance(variables,list) or not 1<=len(variables)<=12 or not all(isinstance(v,str) and VAR.fullmatch(v) and v not in FUNCS for v in variables) or len(set(variables))!=len(variables):
        raise ValueError("Invalid formula variables")
    tree(spec.get("expression"),variables)
    cases=spec.get("tests")
    if not isinstance(cases,list) or not 2<=len(cases)<=12: raise ValueError("Require 2–12 test cases")
    seen=set()
    for case in cases:
        if not isinstance(case,dict) or set(case)!={"inputs","expected"}: raise ValueError("Invalid test case")
        actual=calculate(spec,case["inputs"]); expected=number(case["expected"])
        if not math.isclose(actual,expected,rel_tol=1e-9,abs_tol=1e-12): raise ValueError("Formula test mismatch")
        seen.add(tuple(sorted(case["inputs"].items())))
    if len(seen)<2: raise ValueError("Tests must use different inputs")

BUILTIN={
 "independent-events":{"description":"Joint probability of two independent events; inputs p,q in [0,1].","variables":["p","q"],"expression":"p*q","tests":[{"inputs":{"p":0.5,"q":0.4},"expected":0.2},{"inputs":{"p":0,"q":1},"expected":0}]},
 "binomial-pmf":{"description":"Binomial probability P(X=k); integer 0<=k<=n<=200, 0<=p<=1.","variables":["n","k","p"],"expression":"comb(n,k)*p**k*(1-p)**(n-k)","tests":[{"inputs":{"n":4,"k":2,"p":0.5},"expected":0.375},{"inputs":{"n":1,"k":0,"p":0.2},"expected":0.8}]}
}
