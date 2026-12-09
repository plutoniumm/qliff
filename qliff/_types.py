Bits = list[int]
Targets = tuple[int, ...]
Op = tuple[str, Targets]
Branch = tuple[float, list[Op]]  # (weight, ops)
Instruction = tuple[str, Targets, object]  # (name, targets, arg) in a Circuit
