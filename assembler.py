from typing import List, Tuple
import traceback

# define OPTAB
OPTAB = {
    'STL': '14', 'LDB': '68', 'JSUB': '48', 'LDA': '00', 'COMP': '28',
    'JEQ': '30', 'J': '3C', 'STA': '0C', 'CLEAR': 'B4', 'LDT': '74',
    'TD': 'E0', 'RD': 'D8', 'COMPR': 'A0', 'STCH': '54', 'TIXR': 'B8',
    'JLT': '38', 'STX': '10', 'RSUB': '4C', 'LDCH': '50', 'WD': 'DC'
}
# define registers
REGISTERS = {'A': 0, 'X': 1, 'L': 2, 'B': 3, 'S': 4, 'T': 5, 'F': 6}

# Instruction
class Instruction:
    def __init__(self, label: str, opcode: str, operand: str, format: int = 3):
        self.label = label
        self.opcode = opcode
        self.operand = operand
        self.format = format
        self.location = 0
        self.object_code = ''

# SICXEAssembler
class SICXEAssembler:
    def __init__(self):
        self.symtab = {}
        self.intermediate = []
        self.base_register = None
        self.program_name = ''
        self.program_length = 0
        self.start_address = 0

    # check comment
    def is_comment(self, line: str) -> bool:
        return line.strip().startswith('.')

    # define if label, opcode, operand
    def parse_line(self, line: str) -> Tuple[str, str, str]:
        fields = line.strip().split()
        if not fields:
            return '', '', ''
        if len(fields) >= 3:
            if ',' in fields[1]:
                return '', fields[0], fields[1] + fields[2]
            else:
                return fields[0], fields[1], fields[2]
        elif len(fields) == 2:
            return '', fields[0], fields[1]
        else:
            return '', fields[0], ''

    # print pass1 results
    def print_pass1_info(self):
        print("\n=== Pass 1 Results ===")

        print(f"\nProgram length: {self.program_length:04X} (hex)")

        print("\nSymbol Table (SYMTAB):")

        # Sort the symbol table by ascending location values
        sorted_symtab = sorted(self.symtab.items(), key=lambda x: x[1])

        for symbol, location in sorted_symtab:
            print(f"{symbol:<15} {location:04X}")

        print("\nLocation:")
        print("Loc          Source statement")
        for instr in self.intermediate:
            # BASE and END don't print location
            if instr.opcode == 'BASE' or instr.opcode == 'END':
                print(f"       {instr.label:<10} {instr.opcode:<10} {instr.operand:<15}")
            else:
                print(f"{instr.location:04X}   {instr.label:<10} {instr.opcode:<10} {instr.operand:<15}")

    # print pass2 results
    def print_pass2_info(self):
        print("\n=== Pass 2 Results ===")

        print("\nLoc          Source statement                Object code")
        for instr in self.intermediate:
            # BASE and END don't print location
            if instr.opcode == 'BASE' or instr.opcode == 'END':
                print(f"       {instr.label:<10} {instr.opcode:<10} {instr.operand:<15}")
            else:
                print(f"{instr.location:04X}   {instr.label:<10} {instr.opcode:<10} {instr.operand:<15} {instr.object_code:<10}")

    # pass1
    def pass1(self, input_lines: List[str]) -> None:
        locctr = 0
        first_instruction = True

        for line in input_lines:
            if self.is_comment(line) or not line.strip():
                continue

            # define label, opcode, operand
            label, opcode, operand = self.parse_line(line)

            # define instr
            instr = Instruction(label, opcode, operand)

            # check START situation
            if opcode == 'START':
                self.start_address = int(operand, 16) if operand else 0
                locctr = self.start_address
                self.program_name = label if label else 'PROG'
                self.intermediate.append(instr)
                instr.location = locctr
                continue

            # check if no START
            if first_instruction:
                self.start_address = locctr
                first_instruction = False

            # check label
            if label:
                if label in OPTAB or label in ['START', 'END', 'BYTE', 'WORD', 'RESW', 'RESB', 'BASE']:
                    raise ValueError(f"Invalid label name: {label} (matches reserved word)")
                if label in self.symtab:
                    raise ValueError(f"Duplicate symbol: {label}")
                # record label location
                self.symtab[label] = locctr

            #record instruction location
            instr.location = locctr

            if opcode.startswith('+'):
                instr.format = 4
                locctr += 4
            elif opcode == 'CLEAR' or opcode == 'COMPR' or opcode == 'TIXR':
                instr.format = 2
                locctr += 2
            elif opcode in OPTAB:
                locctr += 3
            elif opcode == 'WORD':
                locctr += 3
            elif opcode == 'RESW':
                locctr += 3 * int(operand)
            elif opcode == 'RESB':
                locctr += int(operand)
            elif opcode == 'BYTE':
                # 1 character for 1 byte
                if operand.startswith('C\''):
                    locctr += len(operand[2:-1])
                # 1 character for 0.5 byte
                elif operand.startswith('X\''):
                    # check if odd number characters
                    if len(operand[2:-1]) % 2 != 0:
                        locctr += (len(operand[2:-1]) // 2 + 1)
                    else:
                        locctr += len(operand[2:-1]) // 2
            elif opcode == 'START' or opcode == 'BASE' or opcode == 'END':
                pass
            else:
                raise ValueError(f"Invalid operation code: {opcode}")

            self.intermediate.append(instr)

        self.program_length = locctr - self.start_address

    # generate object code
    def calculate_object_code(self, instr: Instruction) -> str:
        if instr.opcode == 'END':
            return ''

        # remove '+' if exist and get opcode
        opcode = OPTAB.get(instr.opcode.lstrip('+'), None)

        # get operand
        operand = instr.operand

        # BYTE case
        if instr.opcode == 'BYTE':
            # C'...'
            if operand.startswith("C'") and operand.endswith("'"):
                content = operand[2:-1]
                return ''.join(f'{ord(c):02X}' for c in content)  # find each character ASCII to hex
            # X'...'
            elif operand.startswith("X'") and operand.endswith("'"):
                content = operand[2:-1]
                if all(c in '0123456789ABCDEFabcdef' for c in content):
                    return content.upper()  # return uppercase
                else:
                    raise ValueError(f"Invalid hex constant: {operand}")
            else:
                raise ValueError(f"Invalid BYTE operand: {operand}")

        # skip opcode not in OPTAB
        if not opcode:
            return ''

        op_hex = int(opcode, 16)
        n, i, x, b, p, e = 0, 0, 0, 0, 0, 0
        disp = 0
        addr = 0

        # calculate RSUB object code
        if not operand:
            if instr.opcode == 'RSUB':
                n, i = 1, 1
                op_code = (op_hex & 0xFC) | (n << 1) | i
                return f'{op_code:02X}0000'
            else:
                raise ValueError(f"Invalid operand: {operand}")

        # check for indexed addressing
        if ',X' in operand:
            x = 1
            operand = operand.replace(',X', '')  # remove ,X for further processing

        # format 1: opcode(8)
        if instr.format == 1:
            return f'{op_hex:02X}'

        # format 2: opcode(8) + r1(4) + r2(4)
        elif instr.format == 2:
            r1 = REGISTERS.get(operand.split(',')[0])
            r2 = REGISTERS.get(operand.split(',')[1]) if ',' in operand else 0
            return f'{op_hex:02X}{r1:01X}{r2:01X}'

        # format 3: opcode(6) + n/i/x/b/p/e(1 for each) + disp(12)
        elif instr.format == 3:
            # immediate: n = 0, i = 1
            if operand.startswith('#'):
                n, i = 0, 1
                target = operand.lstrip('#')
                if target.isdigit():
                    disp = int(target)
                elif target in self.symtab:
                    disp = self.symtab[target] - (instr.location + 3) # disp = target - PC
                    p = 1
                else:
                    raise ValueError(f"Invalid #operand: {instr.operand}")

            # indirect: n = 1, i = 0
            elif operand.startswith('@'):
                n, i = 1, 0
                target = operand.lstrip('@')
                if target in self.symtab:
                    disp = self.symtab[target] - (instr.location + 3) # disp = target - PC
                    p = 1
                else:
                    raise ValueError(f"Invalid @operand: {instr.operand}")

            # simple: n = 1, i = 1
            else:
                n, i = 1, 1
                if operand.isdigit():
                    disp = int(operand)
                elif operand in self.symtab:
                    disp = self.symtab[operand] - (instr.location + 3) # disp = target - PC
                    p = 1
                else:
                    raise ValueError(f"Invalid operand: {instr.operand}")

            # handle disp range
            if disp < -2048 or disp > 2047: # if out of disp range change into base-relative
                if self.base_register is not None:
                    disp = self.symtab[operand] - self.base_register
                    b, p = 1, 0
                else:
                    raise ValueError("Displacement out of range and base register not set.")

            # build object code
            op_code = (op_hex & 0xFC) | (n << 1) | i
            flags = (x << 3) | (b << 2) | (p << 1) | e
            return f'{op_code:02X}{flags:01X}{disp & 0xFFF:03X}'

        # format 4: opcode(6) + n/i/x/b/p/e(1 for each) + disp(20)
        elif instr.format == 4:
            e = 1
            # immediate: n = 0, i = 1
            if operand.startswith('#'):
                n, i = 0, 1
                target = operand.lstrip('#')
                if target.isdigit():
                    addr = int(target)
                elif target in self.symtab:
                    addr = self.symtab[target]
                else:
                    raise ValueError(f"Invalid operand: {instr.operand}")

            # indirect: n = 1, i = 0
            elif operand.startswith('@'):
                n, i = 1, 0
                target = operand.lstrip('@')
                if target in self.symtab:
                    addr = self.symtab[target]
                else:
                    raise ValueError(f"Invalid operand: {instr.operand}")

            # simple: n = 1, i = 1
            else:
                n, i = 1, 1
                if operand.isdigit():
                    addr = int(operand)
                elif operand in self.symtab:
                    addr = self.symtab[operand]
                else:
                    raise ValueError(f"Invalid operand: {instr.operand}")

            # build object code
            op_code = (op_hex & 0xFC) | (n << 1) | i
            flags = (x << 3) | (b << 2) | (p << 1) | e
            return f'{op_code:02X}{flags:01X}{addr & 0xFFFFF:05X}'

        return ''  # default

    # pass2
    def pass2(self) -> Tuple[str, List[str], List[str], str]:
        header = ''
        text_records = []
        modification_records = []
        end_record = ''
        current_text_record = ''
        current_text_start = 0

        # H record
        header = f'H{self.program_name:<6} {self.start_address:06X}{self.program_length:06X}'

        # T record
        for instr in self.intermediate:
            if instr.opcode == 'BASE': # return base address
                self.base_register = self.symtab.get(instr.operand, 0)
                continue # skip following

            obj_code = self.calculate_object_code(instr)
            instr.object_code = obj_code # to print pass2 info

            # if RESW or RESB: terminate the current text record
            if instr.opcode in ['RESW', 'RESB']:
                if current_text_record:
                    text_records.append(
                        f'T{current_text_start:06X} {len(current_text_record)//2:02X} {current_text_record}')
                    current_text_record = ''
                continue  # skip following

            if obj_code:
                # start a new T record if necessary
                if not current_text_record or len(current_text_record) + len(obj_code) > 60:
                    if current_text_record:
                        text_records.append(
                            f'T{current_text_start:06X} {len(current_text_record)//2:02X} {current_text_record}')
                    current_text_start = instr.location
                    current_text_record = obj_code
                else:
                    current_text_record += obj_code

                # M record
                if instr.opcode.startswith('+') and instr.operand in self.symtab:
                    modification_records.append(
                        f'M{instr.location + 1:06X}05'
                    )

        # handle the last T record
        if current_text_record:
            text_records.append(f'T{current_text_start:06X} {len(current_text_record)//2:02X} {current_text_record}')

        # E record
        for instr in self.intermediate:
            if instr.opcode == 'END':
                target = instr.operand
                end_record = f'E{self.symtab[target]:06X}'
            else:
                continue

        return header, text_records, modification_records, end_record

def main():
    try:
        input_file = input("Please enter the input file name (e.g., input.asm, input.txt): ").strip()
        output_file = "output.obj"

        with open(input_file, 'r') as f:
            input_lines = f.readlines()

        if not input_lines:
            print(f"\nError: Input file {input_file} is empty.")
            return
        print(f"\nInput file {input_file} read successfully.")

        assembler = SICXEAssembler()
        assembler.pass1(input_lines)

        print("\nPass 1 completed successfully.")

        assembler.print_pass1_info()

        header, text_records, modification_records, end_record = assembler.pass2()

        print("\nPass 2 completed successfully.")

        assembler.print_pass2_info()

        print("\nWriting output to file...")
        with open(output_file, 'w') as f:
            f.write(header + '\n')
            for record in text_records:
                f.write(record + '\n')
            for record in modification_records:
                f.write(record + '\n')
            f.write(end_record)
        print(f"\nObject program successfully written to {output_file}\n")

    except Exception as e:
        print(f"\nError during assembly: {str(e)}\n")
        print(traceback.format_exc())

if __name__ == "__main__":
    main()
