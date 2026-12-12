from parsers._utils import split_roles

print(split_roles("In-game leader Entry"))
# 期望: ['in-game leader', 'entry']

print(split_roles("Rifler, IGL"))
# 期望: ['rifler', 'igl']

print(split_roles("AWPer"))
# 期望: ['awper']