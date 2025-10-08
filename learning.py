import argparse
import os
import sys

def getPath(path):
  if path.startswith('/'):
    return path
  else:
    return '../' + path

if __name__ == '__main__':
  ENGINES = ['dfaminer', 'decomposed', 'roll']
  OUTPUT_FORMAT = ['dot', 'textual']
  OUTPUT_FORMAT_DEFAULT = 'textual'
  DFAMINER_SOLVER_CHOICES = ['cadical103', 'cadical153', 'cadical195', 'gluecard4', 'glucose4', 'glucose42', 'lingeling', 'maplechrono', 'mergesat3', 'minisat22']
  DFAMINER_SOLVER_CHOICES_DEFAULT = 'cadical195'
  DECOMPOSED_METHOD_CHOICES = ['pareto-apta', 'pareto-3dfa', 'states-optimal']
  DECOMPOSED_METHOD_CHOICES_DEFAULT = 'pareto-3dfa'
  DECOMPOSED_SOLVER_CHOICES = ['Cadical195', 'Glucose4']
  DECOMPOSED_SOLVER_CHOICES_DEFAULT = 'Cadical195'
 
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
                               choices=DFAMINER_SOLVER_CHOICES, default=DFAMINER_SOLVER_CHOICES_DEFAULT,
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

  decomposed_parser = subparsers.add_parser('decomposed')
  # decomposed_dfa options, copy/paste/adapted from decomposed_dfa/run_benchmark.py
  decomposed_parser.add_argument('--method', required=True, choices=DECOMPOSED_METHOD_CHOICES,
                                 default=DECOMPOSED_METHOD_CHOICES_DEFAULT,
                                 help='the solution method to use')
  decomposed_parser.add_argument('--json', required=True,
                                 help='JSON input file')
  decomposed_parser.add_argument('--n-dfas-min', type=int,
                                 help="minimum number of DFAs to use")
  decomposed_parser.add_argument("--n-dfas-max", type=int,
                                 help="maximum number of DFAs to use")
  decomposed_parser.add_argument("--solver-fact", choices=DECOMPOSED_SOLVER_CHOICES, 
                                 default=DECOMPOSED_SOLVER_CHOICES_DEFAULT,
                                 help="SAT solver to use")
  decomposed_parser.add_argument("--optimized", action='store_true', default=True,
                                 help="whether optimize the construction")

  generalArgs = main_parser.parse_args()

  match generalArgs.engine:
    case 'dfaminer':
      cmdline = f'cd dfaminer; python3 dfaminer.py --file {getPath(generalArgs.file)} --out {getPath(generalArgs.out)}' 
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
    case 'decomposed':
      cmdline = f'cd decomposed_dfa; python3 run_benchmark.py --json {getPath(generalArgs.json)}'
      match generalArgs.method:
        case 'pareto-apta':
          cmdline = cmdline + ' --test-file test_decomposed.py'
        case 'pareto-3dfa': 
          cmdline = cmdline + ' --test-file test.py'
        case 'states-optimal':
          cmdline = cmdline + ' --test-file test_MinimumNumberStates.py'
      if generalArgs.n_dfas_min:
        cmdline = cmdline + f' --n-dfas-min {generalArgs.n_dfas_min}'
      if generalArgs.n_dfas_max:
        cmdline = cmdline + f' --n-dfas-max {generalArgs.n_dfas_max}'
      if generalArgs.solver_fact:
        cmdline = cmdline + f' --solver-fact {generalArgs.solver_fact}'
      if generalArgs.optimized:
        cmdline = cmdline + f' --optimized {generalArgs.optimized}'
      cmdline = cmdline + '; cd ..'
    case 'roll':
      print('Engine: roll')
  os.system(cmdline)