"""Test utility: execute the two numeric donor lambdas, with host resource inputs.

Unsupported instructions fail. Android resource access is the test boundary;
actual smali controls branches, arithmetic and returned values.
"""
import re
import struct


def f32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


def floating(value):
    return struct.unpack('<f', struct.pack('<I', value & 0xffffffff))[0] if isinstance(value, int) else value


def invoke_suspend(source, fields, colors, designer=False, massive=False, tablet=False):
    anchor = '.method public final invokeSuspend(Ljava/lang/Object;)Ljava/lang/Object;'
    body = source.split(anchor, 1)[1].split('.end method', 1)[0]
    code = [line.split('#', 1)[0].strip() for line in body.splitlines()]
    code = [line for line in code if line and not line.startswith('.')]
    labels = {line: index for index, line in enumerate(code) if line.startswith(':')}
    context = {'kind': 'context'}
    interactor = {'context': context}
    registers = {'p0': {'label': 0, 'this$0': interactor,
                        '$secBlurCustomColorInteractor': interactor,
                        '$secQsUiDisplayModeInteractor': {'kind': 'display'}, **fields}, 'p1': None}
    result = None
    position = 0
    color_reads = []
    for _ in range(2000):
        line = code[position]
        position += 1
        if line.startswith(':'): continue
        operation, _, operands = line.partition(' ')
        args = [part.strip() for part in operands.split(',')]
        if operation.startswith('iget'):
            registers[args[0]] = registers[args[1]][args[2].split('->')[1].split(':')[0]]
        elif operation.startswith('sget'):
            field = args[1].split('->')[1].split(':')[0]
            registers[args[0]] = {'backgroundColorId': 0x7e0607d2,
                                  'bgOverlayColorId': 0x7e060927,
                                  'QUICK_PANEL_BLUR_MASSIVE': massive}.get(field)
        elif operation == 'new-instance':
            registers[args[0]] = {'kind': args[1], 'parts': []}
        elif operation.startswith('const-string'):
            registers[args[0]] = operands.split(',', 1)[1].strip().strip('"')
        elif operation.startswith('const'):
            registers[args[0]] = int(args[1], 0)
        elif operation.startswith('move-result'):
            registers[args[0]] = result
        elif operation == 'move':
            registers[args[0]] = registers[args[1]]
        elif operation == 'check-cast':
            # Host values at this boundary already have the selected donor types.
            pass
        elif operation.startswith('goto'):
            position = labels[args[0]]
        elif operation.startswith('if-'):
            value = registers[args[0]]
            predicate = {'if-eqz': value == 0 or value is None,
                         'if-nez': value != 0 and value is not None,
                         'if-lez': isinstance(value, (int, float)) and value <= 0}
            if operation not in predicate: raise AssertionError('Unsupported branch: ' + line)
            if predicate[operation]: position = labels[args[-1]]
        elif operation.startswith('and-int'):
            registers[args[0]] = registers[args[1]] & int(args[2], 0)
        elif operation.startswith('shr-int'):
            registers[args[0]] = registers[args[1]] >> int(args[2], 0)
        elif operation == 'int-to-float':
            registers[args[0]] = f32(float(registers[args[1]]))
        elif operation == 'div-float':
            registers[args[0]] = f32(floating(registers[args[1]]) / floating(registers[args[2]]))
        elif operation.startswith(('cmpg-float', 'cmpl-float')):
            left, right = floating(registers[args[1]]), floating(registers[args[2]])
            registers[args[0]] = (left > right) - (left < right)
        elif operation.startswith('invoke-'):
            match = re.fullmatch(r'\{([^}]*)\}, (.+)', operands)
            values = [registers[name.strip()] for name in match[1].split(',') if name.strip()]
            target = match[2]
            if '->getColor(I)' in target:
                color_reads.append(values[1])
                color = colors[values[1]]
                result = color - (1 << 32) if color & 0x80000000 else color
            elif '->getResources()' in target: result = {'kind': 'resources'}
            elif '->getBoolean(I)' in target:
                assert values[1] == 0x7e0500b2
                result = designer
            elif '->isTablet()' in target: result = tablet
            elif '->getFirst()' in target: result = values[0][0]
            elif '->intValue()' in target: result = int(values[0])
            elif '->toHexString(I)' in target: result = format(values[0] & 0xffffffff, 'x')
            elif '->areEqual(' in target: result = values[0] == values[1]
            elif '->valueOf(Z)' in target: result = bool(values[0])
            elif 'Ljava/lang/Float;-><init>(F)' in target:
                values[0]['value'] = floating(values[1]); result = None
            elif 'StringBuilder;-><init>' in target:
                values[0]['parts'] = [str(value) for value in values[1:]]; result = None
            elif 'StringBuilder;->append' in target:
                values[0]['parts'].append(str(values[1])); result = values[0]
            elif 'StringBuilder;->toString' in target: result = ''.join(values[0]['parts'])
            elif any(token in target for token in ['->throwOnFailure(', '->getClass()',
                                                   '->tryEmit(', 'TooltipPopup$$ExternalSyntheticOutline0;->m',
                                                   'EmergencyButton$$ExternalSyntheticOutline0;->m',
                                                   '->boxInt(', 'Landroid/util/Log;->d(']): result = 0
            else: raise AssertionError('Unsupported call: ' + target)
        elif operation == 'return-object':
            value = registers[args[0]]
            return (value.get('value') if isinstance(value, dict) else value), color_reads
        else: raise AssertionError('Unsupported instruction: ' + line)
    raise AssertionError('Smali execution did not terminate')
