import argparse
import os
import sys

def getPath(path):
  if path.startswith('/'):
    return path
  else:
    return '../' + path

def getDfaminerParser(subparsers):
  DFAMINER_SOLVER_CHOICES = ['cadical103', 'cadical153', 'cadical195', 'gluecard4', 'glucose4', 'glucose42', 'lingeling', 'maplechrono', 'mergesat3', 'minisat22']
  DFAMINER_SOLVER_CHOICES_DEFAULT = 'cadical195'
  DFAMINER_OUTPUT_FORMAT = ['dot', 'textual']
  DFAMINER_OUTPUT_FORMAT_DEFAULT = 'textual'

  dfaminer_parser = subparsers.add_parser('dfa',
                                          help='use DFAMiner to synthesize deterministic finite automata')
  # dfaminer options, copy/pasted from dfaminer/dfaminer.py
  dfaminer_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, 
                         help='the input file with the positive and negative samples')
  dfaminer_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', required=True, 
                         help='save the output into the specified file')
  dfaminer_parser.add_argument('--of', '--output-format', type=str.lower, dest='output_format',
                               choices=DFAMINER_OUTPUT_FORMAT, default=DFAMINER_OUTPUT_FORMAT_DEFAULT,
                               help='the format for the output (default: %(default)s)')
  dfaminer_parser.add_argument('--intermediate', metavar='path', default=None, 
                               help='path to output the intermediate 3DFA')
  dfaminer_parser.add_argument('-s', '--solver', type=str.lower, dest='solver',
                               choices=DFAMINER_SOLVER_CHOICES, default=DFAMINER_SOLVER_CHOICES_DEFAULT,
                               help='choose the SAT solver (default: %(default)s)')
  dfaminer_parser.add_argument('-l', '--lower', type=int, dest='lower', default=1, 
                               help='the lower bound for the DFA (default: %(default)s)')
  dfaminer_parser.add_argument('-u', '--upper', type=int, dest='upper', default=sys.maxsize, 
                               help='the upper bound for the DFA (default: unlimited)')
  dfaminer_parser.add_argument('-3', '--3dfa', action='store_true', dest='sdfa',
                               help='use three valued DFA for inference')
  dfaminer_parser.add_argument('--nobfs', action='store_true', 
                               help='disable the constraints for BFS tree')
  dfaminer_parser.add_argument('--safety', action='store_true', 
                               help='construct safety DFA for solving parity games')
  dfaminer_parser.add_argument('--verify', action='store_true', 
                               help='verify resultant DFA')
  return dfaminer_parser

def getDfaminerCommandline(args):
  cmdline = f'cd dfaminer; python3 dfaminer.py --file {getPath(args.in_files)} --out {getPath(args.out_files)}' 
  if args.output_format: 
    cmdline = cmdline + f' --output-format {args.output_format}' 
  if args.intermediate: 
    cmdline = cmdline + f' --intermediate {args.intermediate}'
  if args.solver: 
    cmdline = cmdline + f' --solver {args.solver}'
  if args.lower: 
    cmdline = cmdline + f' --lower {args.lower}'
  if args.upper: 
    cmdline = cmdline + f' --upper {args.upper}'
  if args.sdfa: 
    cmdline = cmdline + ' --3dfa'
  if args.nobfs: 
    cmdline = cmdline + ' --nobfs'
  if args.safety: 
    cmdline = cmdline + ' --safety'
  if args.verify: 
    cmdline = cmdline + ' --verify'
  cmdline = cmdline + '; cd ..'
  return cmdline

def getDecomposedParser(subparsers):
  DECOMPOSED_METHOD_CHOICES = ['pareto-apta', 'pareto-3dfa', 'states-optimal']
  DECOMPOSED_METHOD_CHOICES_DEFAULT = 'pareto-3dfa'
  DECOMPOSED_SOLVER_CHOICES = ['Cadical195', 'Glucose4']
  DECOMPOSED_SOLVER_CHOICES_DEFAULT = 'Cadical195'

  decomposed_parser = subparsers.add_parser('ddfa', 
                                            help='synthesize decomposed deterministic finite automata')
  # decomposed_dfa options, copy/paste/adapted from decomposed_dfa/run_benchmark.py
  decomposed_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, 
                                 help='the input file with the positive and negative samples')
  decomposed_parser.add_argument('-m', '--method', choices=DECOMPOSED_METHOD_CHOICES,
                                 default=DECOMPOSED_METHOD_CHOICES_DEFAULT,
                                 help='the solution method to use (default: %(default)s)')
  decomposed_parser.add_argument('--n-min', '--n-dfas-min', type=int, metavar='int', dest='n_dfas_min', default=2,
                                 help='minimum number of DFAs to use (default: %(default)s)')
  decomposed_parser.add_argument('--n-max', '--n-dfas-max', type=int, metavar='int', dest='n_dfas_max',
                                 help='maximum number of DFAs to use (default: coincide with actual n-dfas-min value)')
  decomposed_parser.add_argument('-s', '--solver', dest='solver', choices=DECOMPOSED_SOLVER_CHOICES, 
                                 default=DECOMPOSED_SOLVER_CHOICES_DEFAULT,
                                 help='SAT solver to use (default: %(default)s)')
  decomposed_parser.add_argument('--optimized', action='store_true',
                                 help='whether to optimize the construction')
  return decomposed_parser
  
def getDecomposedCommandline(args):
  cmdline = f'cd decomposed_dfa; python3 run_benchmark.py --json {getPath(args.in_files)}'
  match args.method:
    case 'pareto-apta':
      cmdline = cmdline + ' --test-file test_decomposed.py'
    case 'pareto-3dfa': 
      cmdline = cmdline + ' --test-file test.py'
    case 'states-optimal':
      cmdline = cmdline + ' --test-file test_MinimumNumberStates.py'
  if args.n_dfas_min:
    cmdline = cmdline + f' --n-dfas-min {args.n_dfas_min}'
  if args.n_dfas_max:
    cmdline = cmdline + f' --n-dfas-max {args.n_dfas_max}'
  else:
    cmdline = cmdline + f' --n-dfas-max {args.n_dfas_min}'
  if args.solver:
    cmdline = cmdline + f' --solver-fact {args.solver}'
  if args.optimized:
    cmdline = cmdline + f' --optimized {args.optimized}'
  cmdline = cmdline + '; cd ..'
  return cmdline

def getRollParser(subparsers):
  ROLL_FDFA_CHOICES = ['periodic', 'recurrent', 'syntactic']
  ROLL_FDFA_CHOICES_DEFAULT = 'syntactic'
  ROLL_DS_CHOICES = ['table', 'tree']
  ROLL_DS_CHOICES_DEFAULT = 'table'
  ROLL_APPROX_CHOICES = ['over', 'under']
  ROLL_APPROX_CHOICES_DEFAULT = 'under'

  roll_parser = subparsers.add_parser('dba', 
                                      help='use ROLL to work with Büchi automata')
  # adapted from the ROLL help
  roll_subparsers = roll_parser.add_subparsers(title='command', dest='command',
                                               help='the ROLL command to use')
  
  roll_probability_parser = argparse.ArgumentParser(add_help=False)
  roll_probability_parser.add_argument('-e', metavar='real', required=True, 
                                       help='the probability that the result is not correct')
  roll_probability_parser.add_argument('-d', metavar='real', required=True, 
                                       help='the confidence level of the inclusion check')

  roll_test_parser = roll_subparsers.add_parser('test',
                                                help='test ROLL with randomly generated automata')
  roll_test_parser.add_argument('-n', type=int, metavar='int', required=True,
                                help='the number of states in each automaton')
  roll_test_parser.add_argument('-k', type=int, metavar='int', required=True,
                                help='the number of generated automata')
  
  roll_play_parser = roll_subparsers.add_parser('play', aliases=['p'], 
                                                help='play the teacher role when interacting with ROLL')

  roll_convert_parser = roll_subparsers.add_parser('convert', aliases=['cnv'], 
                                                   help='convert two input automata to the other format')
  roll_convert_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, nargs=2, 
                                   help='the input automata files, of the same BA or HOA type')
  roll_convert_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', required=True, nargs=2, 
                                   help='the output automata files, of the same type opposite of the input')
  
  roll_learn_parser = roll_subparsers.add_parser('learn', aliases=['l'], 
                                                 help='use RABIT or the DK package tool as the teacher to learn the automaton')
  roll_learn_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, nargs=1,
                                 help='the input automaton file, in BA or HOA format')
  roll_learn_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', nargs=1, 
                                 help='save the output HOA automaton into the specified file')

  roll_complement_parser = roll_subparsers.add_parser('complement', aliases=['cmp'], 
                                                      help='use the learning algorithm to complement the input automaton')
  roll_complement_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, nargs=1, 
                                      help='the input automaton, in BA or HOA format')
  roll_complement_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', nargs=1, 
                                      help='save the output HOA automaton into the specified file')
  
  roll_include_parser = roll_subparsers.add_parser('include', aliases=['i'], 
                                                   help='use the learning/congruence-based algorithm to test the inclusion between automata')
  roll_include_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, nargs=2, 
                           help='the input automata files, of the same BA or HOA type')
  roll_include_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', nargs=1, 
                           help='save the output HOA automaton into the specified file')
  
  roll_translate_parser = roll_subparsers.add_parser('translate', aliases=['t'], 
                                                     help='learn the automaton specified by the input LTL formula')
  roll_translate_parser.add_argument('--ltl', type=str, required=True, 
                                     help='the LTL formula to translate')
  roll_translate_parser.add_argument('--fin', action='store_true', 
                                     help='interpret the input LTL formula over finite words')
  roll_translate_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', nargs=1, 
                           help='save the output HOA automaton into the specified file')
  
  roll_sampling_learn_parser = roll_subparsers.add_parser('sampling:learn', aliases=['s:l'], parents=[roll_probability_parser], 
                                                          help='the teacher uses sampling to check equivalence to learn the automaton')
  roll_sampling_learn_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, nargs=2, 
                                          help='the input automata files, of the same BA or HOA type')
  roll_sampling_learn_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', nargs=1, 
                                          help='save the output HOA automaton into the specified file')

  roll_sampling_include_parser = roll_subparsers.add_parser('sampling:include', aliases=['s:i'], parents=[roll_probability_parser],
                                                            help='use sampling to disprove inclusion between automata')
  roll_sampling_include_parser.add_argument('-k', type=int, metavar='int', required=True, 
                                            help='the maximum number of visits allowed for a state')
  roll_sampling_include_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, nargs=2, 
                                            help='the input automata files, of the same BA or HOA type')
  roll_sampling_include_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', nargs=1, 
                                            help='save the output HOA automaton into the specified file')

  roll_congruence_include_parser = roll_subparsers.add_parser('congruence:include', aliases=['c:i'], 
                                                              help='use congruence to prove inclusion between automata')
  roll_congruence_include_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, nargs=2, 
                                              help='the input automata files, of the same BA or HOA type')
  roll_congruence_include_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', nargs=1, 
                                              help='save the output HOA automaton into the specified file')

  roll_parser.add_argument('-c', '--compile', action='store_true', dest='compile', 
                           help='whether to compile ROLL before using it')
  roll_parser.add_argument('-a', '--approx', dest='approx', choices=ROLL_APPROX_CHOICES, default=ROLL_APPROX_CHOICES_DEFAULT, 
                           help='type of approximation in BA construction for FDFAs (default: %(default)s)')
  roll_parser.add_argument('--bs', action='store_true', 
                           help='use binary search for finding a suffix in counterexample')
  roll_parser.add_argument('--bsim', action='store_true', 
                           help='use the backward simulation in congruence-based algorithm')
  roll_parser.add_argument('--congr', action='store_true', 
                           help='use the congruence-based algorithm for inclusion checking')
  roll_parser.add_argument('--congro', action='store_true', 
                           help='use the asymptotically optimal congruence-based algorithm for inclusion checking')
  roll_parser.add_argument('--dba', action='store_true', 
                           help='transition-based DBA as the learning target')
  roll_parser.add_argument('--fdfa', choices=ROLL_FDFA_CHOICES, default=ROLL_FDFA_CHOICES_DEFAULT,
                           help='type of FDFA for learning an ω-regular language (default: %(default)s)')
  roll_parser.add_argument('--ds', choices=ROLL_DS_CHOICES, default=ROLL_DS_CHOICES_DEFAULT, 
                           help='type of data structure used for learning (default: %(default)s)')
  roll_parser.add_argument('--dot', action='store_true', 
                           help='output automaton in DOT format')
  roll_parser.add_argument('--fsim', action='store_true', 
                           help='use forward simulation in congruence-based algorithm')
  roll_parser.add_argument('--kb', type=int, metavar='int', 
                           help='size of the knowledge base')
  roll_parser.add_argument('--lazyeq', action='store_true', 
                           help='use equivalence check as the last resort')
  roll_parser.add_argument('--ldba', action='store_true', 
                           help='use limit-deterministic BA as the learned BA')
  roll_parser.add_argument('--ldollar', action='store_true', 
                           help='use L$ automata for learning an ω-regular language')
  roll_parser.add_argument('--limit', action='store_true', 
                           help='use limit FDFA for learning an ω-regular language')
  roll_parser.add_argument('--log', type=str, metavar='file', 
                           help='output log to the specified file')
  roll_parser.add_argument('--mp', action='store_true', 
                           help='use the Maler-Pnueli algorithm for learning weak DBA language')
  roll_parser.add_argument('--ncsb', action='store_true', 
                           help='use the NCSB algorithm for complementation')
  roll_parser.add_argument('-p', '--prob', type=float, metavar='real', dest='prob', 
                           help='probability to terminate during sampling')
  roll_parser.add_argument('--par', action='store_true', 
                           help='RABIT and Spot work in parallel in the complement teacher')
  roll_parser.add_argument('--rev', action='store_true', 
                           help='complement teacher to learn the target nondeterministic BA')
  roll_parser.add_argument('--sim', action='store_true', 
                           help='use forward/backward simulation in congruence-based algorithm')
  roll_parser.add_argument('--spot', action='store_true', 
                           help='use Spot for checking inclusion in learning/complementation')
  roll_parser.add_argument('-v', '--verbose', dest='verbose', action='count', default=0, 
                           help='increase output verbosity')
  roll_parser.add_argument('--wdba-limit', action='store_true', 
                           help='use weak DBA as the learning target via Limit FDFA')
  roll_parser.add_argument('--wdba-leading', action='store_true', 
                           help='use weak DBA as the learning target via learning leading DFA')
  return roll_parser

def getRollCommandline(args):
  cmdline = 'cd roll;' 
  if args.compile:
    cmdline = cmdline + ' ./build.sh 1>/dev/null 2>&1;'
  cmdline = cmdline + ' java -jar ROLL.jar'
  match args.command:
    case 'test':
      cmdline = cmdline + f' test {args.k} {args.n}'
    case 'play':
      cmdline = cmdline + ' play'
    case 'convert':
      cmdline = cmdline + f' convert {getPath(args.in_files[0])} {getPath(args.in_files[1])} -out2 {getPath(args.out_files[0])} {getPath(args.out_files[1])}'
    case 'learn':
      cmdline = cmdline + f' learn {getPath(args.in_files[0])}'
      if args.out_files:
        cmdline = cmdline + f' -out {getPath(args.out_files[0])}'
    case 'complement':
      cmdline = cmdline + f' complement {getPath(args.in_files[0])}'      
      if args.out_files:
        cmdline = cmdline + f' -out {getPath(args.out_files[0])}'
    case 'include':
      cmdline = cmdline + f' include {getPath(args.in_files[0])} {getPath(args.in_files[1])}'
      if args.out_files:
        cmdline = cmdline + f' -out {getPath(args.out_files[0])}'
    case 'translate':
      cmdline = cmdline + f' translate {args.ltl}'
      if args.fin:
        cmdline = cmdline + ' -fin'
      if args.out_files:
        cmdline = cmdline + f' -out {getPath(args.out_files[0])}'
    case 'sampling:learn':
      cmdline = cmdline + f' sameq {args.e} {args.d} {getPath(args.in_files[0])}'
      if args.out_files:
        cmdline = cmdline + f' -out {getPath(args.out_files[0])}'
    case 'sampling:include':
      cmdline = cmdline + f' include2 {args.e} {args.d} {args.k} {getPath(args.in_files[0])} {getPath(args.in_files[1])}'
      if args.out_files:
        cmdline = cmdline + f' -out {getPath(args.out_files[0])}'
    case 'congruence:include':
      cmdline = cmdline + f' include3 {args.in_files[0]} {args.in_files[1]}'
      if args.out_files:
        cmdline = cmdline + f' -out {getPath(args.out_files[0])}'
  if args.approx:
    cmdline = cmdline + f' -{args.approx}'
  if args.bs:
    cmdline = cmdline + ' -bs'
  if args.bsim:
    cmdline = cmdline + ' -bsim'
  if args.congr:
    cmdline = cmdline + ' -congr'
  if args.congro:
    cmdline = cmdline + ' -congro'
  if args.dba:
    cmdline = cmdline + ' -dba'
  if args.dot:
    cmdline = cmdline + ' -dot'
  if args.ds:
    cmdline = cmdline + f' -{args.ds}'
  if args.fdfa:
    cmdline = cmdline + f' -{args.fdfa}'
  if args.fsim:
    cmdline = cmdline + ' -fsim'
  if args.kb:
    cmdline = cmdline + f' -kb {args.kb}'
  if args.lazyeq:
    cmdline = cmdline + ' -lazyeq'
  if args.ldba:
    cmdline = cmdline + ' -ldba'
  if args.ldollar:
    cmdline = cmdline + ' -ldollar'
  if args.limit:
    cmdline = cmdline + ' -limit'
  if args.log:
    cmdline = cmdline + f' -log {getPath(args.log)}'
  if args.mp:
    cmdline = cmdline + ' -mp'
  if args.ncsb:
    cmdline = cmdline + ' -ncsb'
  if args.prob:
    cmdline = cmdline + f' -p {args.prob}'
  if args.par:
    cmdline = cmdline + ' -par'
  if args.rev:
    cmdline = cmdline + ' -rev'
  if args.sim:
    cmdline = cmdline + ' -sim'
  if args.spot:
    cmdline = cmdline + ' -spot'
  if args.verbose:
    cmdline = cmdline + f' -v {min(2,args.verbose)}'
  if args.wdba_limit:
    cmdline = cmdline + ' -wdba'
  if args.wdba_leading:
    cmdline = cmdline + ' -wdba2'
  cmdline = cmdline + '; cd ..'
  return cmdline

def getRTAParser(subparsers):
  rta_parser = subparsers.add_parser('drta', 
                                     help='synthesize deterministic real time automata')
  rta_parser.add_argument('-i', '--in', metavar='file', dest='in_files', required=True, 
                          help='the input file with the positive and negative timed samples')
  rta_parser.add_argument('-o', '--out', type=str, metavar='file', dest='out_files', 
                          help='save the output automaton into the specified DOT file')
 
def getRTACommandline(args):
  cmdline = f'python3 RTA/test_encoding.py {args.in_files}'
  filename = str(args.in_files).removesuffix('.py').split('/')[-1]
  if args.out_files:
    cmdline = cmdline + f' --save-files && mv "traces_output/{filename}/tdrta_optimized_visualization" {args.out_files}'
  cmdline = cmdline + ' && rm -rf traces_output'
  return cmdline

if __name__ == '__main__':
 
  main_parser = argparse.ArgumentParser(description='Learn different types of automata', exit_on_error=True)

  subparsers = main_parser.add_subparsers(title='automaton type', dest='type', description='type of automata to work with')

  getRollParser(subparsers)
  
  getDecomposedParser(subparsers)

  getDfaminerParser(subparsers)

  getRTAParser(subparsers)

  generalArgs = main_parser.parse_args()

  cmdline = 'echo "No automaton type specified; check the help to know how to specify it"'

  match generalArgs.type:
    case 'dba':
      cmdline = getRollCommandline(generalArgs)
    case 'ddfa':
      cmdline = getDecomposedCommandline(generalArgs)
    case 'dfa':
      cmdline = getDfaminerCommandline(generalArgs)
    case 'drta':
      cmdline = getRTACommandline(generalArgs)
  os.system(cmdline)
  
