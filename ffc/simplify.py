
import sympy

def simplify(code):
  lines = split_code(code)

  # replace array subscripts
  for i,line in enumerate(lines):
    lines[i][1] = replace_array_subscripts( [line[1]] )[0]
    lines[i][2] = replace_array_subscripts( [line[2]] )[0]

  # paste known variables into later occurrences
  lines = substitute_variables(lines)

  # compute possible array accesses
  for l,line in enumerate(lines):
    for i in range(1,3):
      while line[i].find('[') > -1:
        left = line[i].find('[')
        right = left + line[i][left:].find(']')
        line[i] = line[i][:left+1] + str(sympy.simplify(line[i][left+1:right])) + line[i][right:]
        lines[l][i] = replace_array_subscripts( [line[i]] )[0]

  # paste known variables into later occurrences
  lines = substitute_variables(lines,ignore=[lines[-1][1]])

  # simplify lines
  for l,line in enumerate(lines):
    lines[l][2] = sympy.factor( sympy.simplify( line[2].replace('std::','') ) )

  new_code = []

  # get the remaining/last relevant and unique lines
  for line in reversed(lines):
    if line[0] == None:
      name = replace_array_subscripts( [line[1]], True )[0]
      expr = replace_array_subscripts( [str(line[2])], True )[0]
      new_code = [name + ' = ' + expr + ";" ] + new_code

  return new_code

def substitute_variables(lines, ignore=[]):
  special_characters = ["+", "-", "*", "/", "=", ".", " ", ";", "(", ")", "\\", "{", "}", "[","]", "!"]
  remove = []
  for i,line in enumerate(lines):
    if line[0] in ignore:
      continue
    for l in range(i+1,len(lines)):
      old = line[1]
      new  = line[2]
      phrase  = lines[l][2]
      pos = phrase.find(old)
      while pos != -1 and pos < len(phrase) and old in phrase[pos:]:
        if (pos == 0 or phrase[pos-1] in special_characters) and \
            (pos+len(old) >= len(phrase) or phrase[pos+len(old)] in special_characters):
          phrase = phrase[:pos] + new + phrase[pos+len(old):]
          remove.append(i)
        if not old in phrase[pos+1:]:
          pos = -1
        else:
          pos = pos + phrase[pos+1:].find(old) + 1
        lines[l][2] = phrase
      if old == lines[l][1]:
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
  code = [ line.replace('\\\n','') for line in code if not (len(line) == 0 or line.startswith("//")) ]
  for line in code:
    type = None
    name = None
    expr = None
    expr = ''.join(line[line.find('=')+1:-1].split())
    for type_ in types:
      if line.find(type_[0]) == 0:
        if [ t for t in type_ if -1 < line.find(t) < line.find('=') ]:
          type = type_
          break
    type_len = 0
    if type:
      for t in type:
        type_len += len(t) + 1
    name = ''.join(line[type_len:type_len+line[type_len:].find(' ')].split())
    # make plain assignements
    if line[line.find('=')-1] in ['+', '-', '*', '/']:
      expr = name + ' ' + line[line.find('=')-1] + expr
    for l in expand_aggregates([type,name,expr]):
      splitcode.append( l )
  return splitcode

def expand_aggregates(line):
  if line[0] != None and line[1].endswith(']') and line[2].startswith('{'):
    num_elements = int( line[1][line[1].find('[')+1:line[1].find(']') ] )
    variable_name = line[1][:line[1].find('[')]
    rhs = line[2][1:-1].split(',')
    if num_elements != len(rhs):
      print('Error in expand_aggregates():', num_elements,' != len(', rhs, ')')
    return [ [line[0],str(str(variable_name)+'['+str(i)+']'),str(v)] for i,v in enumerate(rhs) ]
  else:
    return [line]

def replace_array_subscripts(lines,reversed=False):
  replacements = [ ['[0]', '_zero_'],   ['[1]', '_one_'],    ['[2]', '_two_'],
                   ['[3]', '_three_'],  ['[4]', '_four' ],   ['[5]', '_five' ],
                   ['[6]', '_six_' ],   ['[7]', '_seven_' ], ['[8]', '_eight_' ],
                   ['[9]', '_nine_' ],  [ '[10]', '_ten_' ], [ '[11]', '_eleven' ],
                   [ '[12]', '_twelve' ],    [ '[13]', '_thirteen_' ],
                   [ '[14]', '_fourteen_' ], [ '[15]', '_fifteen_' ],
                   [ '[16]', '_sixteen_' ],  [ '[17]', '_seventeen_' ],
                   [ '[18]', '_eighteen_' ], [ '[19]', '_nineteen_' ],
                   [ '[20]', '_twenty_' ],   [ '[21]', '_twentyone_' ] ]
  for i in range(len(lines)):
    for r in replacements:
      if reversed:
        lines[i] = lines[i].replace(r[1], r[0])
      else:
        lines[i] = lines[i].replace(r[0], r[1])
  return lines
