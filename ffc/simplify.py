
import sympy


def simplify(code):
  lines = split_code(code)

  # replace array subscripts
  for i, line in enumerate(lines):
    lines[i][1] = replace_array_subscripts(line[1])
    lines[i][2] = replace_array_subscripts(line[2])

  for i in range(0, 2):
    # paste known variables into later occurrences
    lines = substitute_variables(lines)

    # compute possible array accesses
    lines = simplify_array_accesses(lines)

    # paste known variables into later occurrences
    lines = substitute_variables(lines)

    # compute possible array accesses
    lines = simplify_array_accesses(lines)

    # simplify expressions
    lines = simplify_expressions(lines)

  new_code = []

  # get the remaining/last relevant and unique lines
  for line in reversed(lines):
    if line[0] == None:
      name = replace_array_subscripts(line[1], True)
      expr_cse = sympy.cse(sympy.N(sympy.simplify(line[2]), 12))
      for cse in expr_cse[0]:
        tmp = replace_array_subscripts(str(cse[1]), True)
        new_code.append('const double ' +
                str(cse[0]) + ' = ' + tmp + ';')
      tmp = replace_array_subscripts(str(expr_cse[1])[1:-1], True)
      new_code.append(
        name + ' = ' + replace_exponents(''.join(tmp)) + ";")

  return new_code


def substitute_variables(lines, ignore=[]):
  special_characters = ["+", "-", "*", "/", "=", "_", ".", " ", ";",
                        "(", ")", "\\", "{", "}", "[", "]", "!"]
  remove = []
  for i, line in enumerate(lines):
    if line[0] in ignore:
      continue
    for l in range(i+1, len(lines)):
      old = str(line[1])
      new = str(line[2])
      phrase = str(lines[l][2])
      pos = phrase.find(old)
      while pos != -1 and pos < len(phrase) and old in phrase[pos:]:
        if (pos == 0 or phrase[pos-1] in special_characters) and \
            (pos+len(old) >= len(phrase) or phrase[pos+len(old)] in special_characters):
          phrase = phrase[:pos] + \
            "(" + new + ")" + phrase[pos+len(old):]
          remove.append(i)
        if not old in phrase[pos+1:]:
          pos = -1
        else:
          pos = pos + phrase[pos+1:].find(old) + 1
        lines[l][2] = phrase
      if old == lines[l][1]:
        remove.append(i)
        break
  remove = sorted(list(set(remove)))
  for i in reversed(remove):
    del lines[i]
  return lines


def split_code(code):
  types = [["double"],
           ["const", "double"],
           ["const", "double", "*", "const", "*"],
           ["static", "const", "double"],
           ["int"],
           ["const", "int"],
           ["unsigned", "int"],
           ["bool"],
           ["const", "bool"],
           ["static", "unsigned", "int"],
           ["const", "unsigned", "int"]]
  splitcode = []
  code = [line.replace('\\\n', '') for line in code if not (
    len(line) == 0 or line == '' or line.startswith("//"))]
  code = unroll_loops( code )
  for line in code:
    type = None
    name = None
    expr = None
    expr = ''.join(line[line.find('=')+1:-1].split())
    for type_ in types:
      if line.find(type_[0]) == 0:
        if [t for t in type_ if -1 < line.find(t) < line.find('=')]:
          type = type_
          break
    type_len = 0
    if type:
      for t in type:
        type_len += len(t) + 1
    name = ''.join(
      line[type_len:type_len+line[type_len:].find(' ')].split())
    # make plain assignements
    if line[line.find('=')-1] in ['+', '-', '*', '/']:
      expr = name + ' ' + line[line.find('=')-1] + expr
    for l in expand_aggregates([type, name, expr]):
      splitcode.append(l)
  return splitcode


def unroll_loops( code ):
  unrolled = []
  # for i, line in enumerate( code ):
  #   if line.find( "for (" ) > -1:
  #     for_line = line
  #     loop_body = []
  #     if not code[i+1].startswith( "{" ):
  #       print ( "ERROR: " + code[i+1] )
  #     index = i+2
  #     while not code[index].startswith("}"):
  #       loop_body.append( code[index] )
  #       index = index + 1
  #       loop_var = for_line[for_line.find("; "): ]
  #       print( "loop:" )
  #       print( for_line )
  #       print( loop_body )
  #   else:
  #     unrolled.append( line )
  # return unrolled
  return code


def replace_exponents(expr):
  special_characters = ["+", "-", "*", "/", "(", ")"]
  for c in special_characters:
    expr = expr.replace(c, ' ' + c + ' ')
  expr = ' '.join(expr.split()).replace('* *', '**').split()
  new_expr = ''
  i = 0
  while i < len(expr):
    if i+2 < len(expr) and expr[i+1] == '**':
      new_expr += expr[i]
      for j in range(1, int(expr[i+2])):
        new_expr += '*' + expr[i]
      i += 3
    else:
      new_expr += expr[i]
      i = i + 1
  return new_expr


def simplify_expressions(lines):
  for l, line in enumerate(lines):
    lines[l][2] = str(sympy.N(sympy.nsimplify(sympy.simplify(
      line[2].replace('std::', '')), tolerance=1e-12), 12))
  return lines


def simplify_array_accesses(lines):
  for l, line in enumerate(lines):
    for i in range(1, 3):
      line[i] = replace_array_subscripts(line[i], True)
      while line[i].find('[') > -1:
        left = line[i].find('[')
        right = line[i].find(']')
        line[i] = line[i][:left+1] + \
          str(sympy.simplify(line[i][left+1:right])) + line[i][right:]
        pos = line[i].find(']')
        line[i] = replace_array_subscripts(
          line[i][:pos+1]) + line[i][pos+1:]
      lines[l][i] = line[i].replace(' ', '')
  return lines


def expand_aggregates(line):
  if line[0] != None and line[1].endswith(']') and line[2].startswith('{'):
    num_elements = int(line[1][line[1].find('[')+1:line[1].find(']')])
    variable_name = line[1][:line[1].find('[')]
    rhs = line[2][1:-1].split(',')
    if num_elements != len(rhs):
      print('Error in expand_aggregates():',
          num_elements, ' != len(', rhs, ')')
    return [[line[0], str(str(variable_name)+'['+str(i)+']'), str(v)] for i, v in enumerate(rhs)]
  else:
    return [line]


def replace_array_subscripts(string, reversed=False):
  if not reversed:
    return string.replace("[", "_bracketopen_").replace("]", "_bracketclose_")
  else:
    return string.replace("_bracketclose_", "]").replace("_bracketopen_", "[")
