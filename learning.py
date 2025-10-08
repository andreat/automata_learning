import argparse
import os
import sys

if __name__ == '__main__':
  ENGINES = ['dfaminer', 'decomposed', 'roll']
  OUTPUT_FORMAT = ['dot', 'textual']
  OUTPUT_FORMAT_DEFAULT = 'textual'
  SOLVER_CHOICES = ['cadical103', 'cadical153', 'cadical195', 'gluecard4', 'glucose4', 'glucose42', 'lingeling', 'maplechrono', 'mergesat3', 'minisat22']
  SOLVER_CHOICES_DEFAULT = 'cadical195'
 
  main_parser = argparse.ArgumentParser(description='Learning different types of automata')
  
  subparsers = main_parser.add_subparsers(title='engine', dest='engine', description="specific engine to be used")

  dfaminer_parser = subparsers.add_parser('dfaminer')
  # dfaminer options, copy/pasted from dfaminer/dfaminer.py
  dfaminer_parser.add_argument('--file', metavar='path', required=True,
                               help='path to input sample file')
  dfaminer_parser.add_argument('--out', metavar='path', required=True,
                               help='path to output DFA')
  dfaminer_parser.add_argument('--output-format', type=str.lower, required=False,
                               choices=OUTPUT_FORMAT, default=OUTPUT_FORMAT_DEFAULT,
                               help='the format for the output')
  dfaminer_parser.add_argument('--intermediate', metavar='path', required=False, default=None,
                               help='path to output the intermediate 3DFA')
  dfaminer_parser.add_argument('--solver', type=str.lower, required=False,
                               choices=SOLVER_CHOICES, default=SOLVER_CHOICES_DEFAULT,
                               help='choose the SAT solver')
  dfaminer_parser.add_argument('--lower', type=int, required=False, default=1,
                               help='the lower bound for the DFA')
  dfaminer_parser.add_argument('--upper', type=int, required=False, default=sys.maxsize,
                               help='the upper bound for the DFA')
  dfaminer_parser.add_argument('--3dfa', action='store_true', required=False,
                               default=False, dest='sdfa',
                               help='use three valued DFA for inference')
  dfaminer_parser.add_argument('--nobfs', action='store_true', required=False, default=False,
                               help='disable the constraints for BFS tree')
  dfaminer_parser.add_argument('--safety', action='store_true', required=False, default=False,
                               help='construct safety DFA for solving parity games')
  dfaminer_parser.add_argument('--verify', action='store_true', required=False, default=False,
                               help='verify resultant DFA')

  generalArgs = main_parser.parse_args()

  match generalArgs.engine:
    case 'dfaminer':
      if generalArgs.file is None:
        print("Missing mandatory option --file")
      elif generalArgs.out is None:
        print("Missing mandatory option --out")
      else:
        cmdline = f'cd dfaminer; python3 dfaminer.py --file ../{generalArgs.file} --out ../{generalArgs.out}' 
        if generalArgs.output_format: 
          cmdline = cmdline + f' --output-format {generalArgs.output_format}' 
        if generalArgs.intermediate: 
          cmdline = cmdline + f' --intermediate {generalArgs.intermediate}'
        if generalArgs.solver: 
          cmdline = cmdline + f' --solver {generalArgs.solver}'
        if generalArgs.lower: 
          cmdline = cmdline + f' --lower {generalArgs.lower}'
        if generalArgs.upper: 
          cmdline = cmdline + f' --upper {generalArgs.upper}'
        if generalArgs.sdfa: 
          cmdline = cmdline + f' --3dfa {generalArgs.sdfa}'
        if generalArgs.nobfs: 
          cmdline = cmdline + f' --nobfs {generalArgs.nobfs}'
        if generalArgs.safety: 
          cmdline = cmdline + f' --safety {generalArgs.safety}'
        if generalArgs.verify: 
          cmdline = cmdline + f' --verify {generalArgs.verify}'
        cmdline = cmdline + '; cd ..'
        os.system(cmdline)
    case 'decomposed':
      print('Engine: decomposed_dfa')
    case 'roll':
      print('Engine: roll')