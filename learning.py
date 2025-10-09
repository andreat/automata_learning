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

  dfaminer_parser = subparsers.add_parser('dfaminer', 
                                          help='use DFAMiner to synthesize DFAs')
  # dfaminer options, copy/pasted from dfaminer/dfaminer.py
  dfaminer_parser.add_argument('--file', metavar='path', required=True, 
                               help='path to input sample file')
  dfaminer_parser.add_argument('--out', metavar='path', required=True, 
                               help='path to output DFA')
  dfaminer_parser.add_argument('--output-format', type=str.lower, 
                               choices=DFAMINER_OUTPUT_FORMAT, default=DFAMINER_OUTPUT_FORMAT_DEFAULT,
                               help='the format for the output (default: %(default)s)')
  dfaminer_parser.add_argument('--intermediate', metavar='path', default=None, 
                               help='path to output the intermediate 3DFA')
  dfaminer_parser.add_argument('--solver', type=str.lower, 
                               choices=DFAMINER_SOLVER_CHOICES, default=DFAMINER_SOLVER_CHOICES_DEFAULT,
                               help='choose the SAT solver (default: %(default)s)')
  dfaminer_parser.add_argument('--lower', type=int, default=1, 
                               help='the lower bound for the DFA (default: %(default)s)')
  dfaminer_parser.add_argument('--upper', type=int, default=sys.maxsize, 
                               help='the upper bound for the DFA (default: unlimited)')
  dfaminer_parser.add_argument('--3dfa', action='store_true', dest='sdfa',
                               help='use three valued DFA for inference')
  dfaminer_parser.add_argument('--nobfs', action='store_true', 
                               help='disable the constraints for BFS tree')
  dfaminer_parser.add_argument('--safety', action='store_true', 
                               help='construct safety DFA for solving parity games')
  dfaminer_parser.add_argument('--verify', action='store_true', 
                               help='verify resultant DFA')
  return dfaminer_parser

def getDfaminerCommandline(args):
  cmdline = f'cd dfaminer; python3 dfaminer.py --file {getPath(args.file)} --out {getPath(args.out)}' 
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
    cmdline = cmdline + f' --3dfa {args.sdfa}'
  if args.nobfs: 
    cmdline = cmdline + f' --nobfs {args.nobfs}'
  if args.safety: 
    cmdline = cmdline + f' --safety {args.safety}'
  if args.verify: 
    cmdline = cmdline + f' --verify {args.verify}'
  cmdline = cmdline + '; cd ..'
  return cmdline

def getDecomposedParser(subparsers):
  DECOMPOSED_METHOD_CHOICES = ['pareto-apta', 'pareto-3dfa', 'states-optimal']
  DECOMPOSED_METHOD_CHOICES_DEFAULT = 'pareto-3dfa'
  DECOMPOSED_SOLVER_CHOICES = ['Cadical195', 'Glucose4']
  DECOMPOSED_SOLVER_CHOICES_DEFAULT = 'Cadical195'

  decomposed_parser = subparsers.add_parser('decomposed', 
                                            help='synthesize decomposed DFAs')
  # decomposed_dfa options, copy/paste/adapted from decomposed_dfa/run_benchmark.py
  decomposed_parser.add_argument('method', choices=DECOMPOSED_METHOD_CHOICES,
                                 default=DECOMPOSED_METHOD_CHOICES_DEFAULT,
                                 help='the solution method to use (default: %(default)s)')
  decomposed_parser.add_argument('--json', metavar='file', required=True,
                                 help='JSON input file')
  decomposed_parser.add_argument('--n-dfas-min', type=int, metavar='int',
                                 help="minimum number of DFAs to use")
  decomposed_parser.add_argument("--n-dfas-max", type=int, metavar='int',
                                 help="maximum number of DFAs to use")
  decomposed_parser.add_argument("--solver-fact", choices=DECOMPOSED_SOLVER_CHOICES, 
                                 default=DECOMPOSED_SOLVER_CHOICES_DEFAULT,
                                 help="SAT solver to use (default: %(default)s)")
  decomposed_parser.add_argument("--optimized", action='store_true',
                                 help="whether to optimize the construction")
  return decomposed_parser
  
def getDecomposedCommandline(args):
  cmdline = f'cd decomposed_dfa; python3 run_benchmark.py --json {getPath(args.json)}'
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
  if args.solver_fact:
    cmdline = cmdline + f' --solver-fact {args.solver_fact}'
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

  roll_parser = subparsers.add_parser('roll', 
                                      help='use ROLL to work with Büchi automata')
  # adapted from the ROLL help
  roll_subparsers = roll_parser.add_subparsers(title='command', dest='command',
                                               help='the ROLL command to use')
  
  roll_input_automaton_single_parser = argparse.ArgumentParser(add_help=False)
  roll_input_automaton_single_parser.add_argument('--aut', metavar='file', required=True, 
                                         help='the input automaton, in BA or HOA format')

  roll_input_automata_double_parser = argparse.ArgumentParser(add_help=False)
  roll_input_automata_double_parser.add_argument('--aut1', dest='aut_first', metavar='file', required=True, 
                                         help='the first input automaton, in BA or HOA format')
  roll_input_automata_double_parser.add_argument('--aut2', dest='aut_second', metavar='file', required=True, 
                                         help='the second input automaton, in BA or HOA format')
  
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
  roll_convert_parser.add_argument('--in1', dest='in_first', metavar='file', type=str, required=True,
                                   help='the first automaton to convert, in BA format')
  roll_convert_parser.add_argument('--in2', dest='in_second', metavar='file', type=str, required=True,
                                   help='the second automaton to convert, in BA format')
  roll_convert_parser.add_argument('--out1', dest='out_first', metavar='file', type=str, required=True,
                                   help='the first output HOA automaton')
  roll_convert_parser.add_argument('--out2', dest='out_second', metavar='file', type=str, required=True,
                                   help='the second output HOA automaton')
  
  roll_learn_parser = roll_subparsers.add_parser('learn', aliases=['l'], parents=[roll_input_automaton_single_parser], 
                                                 help='use RABIT or the DK package tool as the teacher to learn the automaton')

  roll_complement_parser = roll_subparsers.add_parser('complement', aliases=['cmp'], parents=[roll_input_automaton_single_parser], 
                                                      help='use the learning algorithm to complement the input automaton')
  
  roll_include_parser = roll_subparsers.add_parser('include', aliases=['i'], parents=[roll_input_automata_double_parser], 
                                                   help='use the learning/congruence-based algorithm to test the inclusion between automata')
  
  roll_translate_parser = roll_subparsers.add_parser('translate', aliases=['t'], 
                                                     help='learn the automaton specified by the input LTL formula')
  roll_translate_parser.add_argument('--ltl', type=str, required=True, 
                                     help='the LTL formula to translate')
  roll_translate_parser.add_argument('--fin', action='store_true', 
                                     help='interpret the input LTL formula over finite words')
  
  roll_sampling_learn_parser = roll_subparsers.add_parser('sampling:learn', aliases=['s:l'], 
                                                          parents=[roll_input_automaton_single_parser, roll_probability_parser], 
                                                          help='the teacher uses sampling to check equivalence to learn the automaton')

  roll_sampling_include_parser = roll_subparsers.add_parser('sampling:include', aliases=['s:i'], 
                                                            parents=[roll_input_automata_double_parser, roll_probability_parser],
                                                            help='use sampling to disprove inclusion between automata')
  roll_sampling_include_parser.add_argument('-k', type=int, metavar='int', required=True, 
                                            help='the maximum number of visits allowed for a state')

  roll_congruence_include_parser = roll_subparsers.add_parser('congruence:include', aliases=['c:i'], parents=[roll_input_automata_double_parser], 
                                                              help='use congruence to prove inclusion between automata')

  roll_parser.add_argument('--compile', action='store_true', 
                           help='whether to compile ROLL before using it')
  roll_parser.add_argument('--approx', choices=ROLL_APPROX_CHOICES, default=ROLL_APPROX_CHOICES_DEFAULT, 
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
  roll_parser.add_argument('--out', type=str, metavar='file', 
                           help='output learned automaton into the specified file')
  roll_parser.add_argument('--p', type=float, metavar='real', 
                           help='probability to terminate during sampling')
  roll_parser.add_argument('--par', action='store_true', 
                           help='RABIT and Spot work in parallel in the complement teacher')
  roll_parser.add_argument('--rev', action='store_true', 
                           help='complement teacher to learn the target nondeterministic BA')
  roll_parser.add_argument('--sim', action='store_true', 
                           help='use forward/backward simulation in congruence-based algorithm')
  roll_parser.add_argument('--spot', action='store_true', 
                           help='use Spot for checking inclusion in learning/complementation')
  roll_parser.add_argument('-v', action='count', default=0, 
                           help='increase output verbosity')
  roll_parser.add_argument('--wdba-limit', action='store_true', 
                           help='use weak DBA as the learning target via Limit FDFA')
  roll_parser.add_argument('--wdba-leading', action='store_true', 
                           help='use weak DBA as the learning target via learning leading DFA')
  return roll_parser

def getRollCommandline(args):
  cmdline = 'cd roll;' 
  if args.compile:
    cmdline = cmdline + ' ./build.sh;'
  cmdline = cmdline + ' java -jar ROLL.jar'
  match args.command:
    case 'test':
      cmdline = cmdline + f' test {args.k} {args.n}'
    case 'play':
      cmdline = cmdline + ' play'
    case 'convert':
      cmdline = cmdline + f' convert {getPath(args.in_first)} {getPath(args.in_second)} -out2 {getPath(args.out_first)} {getPath(args.out_second)}'
    case 'learn':
      cmdline = cmdline + f' learn {getPath(args.aut)}'
    case 'complement':
      cmdline = cmdline + f' complement {getPath(args.aut)}'      
    case 'include':
      cmdline = cmdline + f' include {getPath(args.aut_first)} {getPath(args.aut_second)}'
    case 'translate':
      cmdline = cmdline + f' translate {args.ltl}'
      if args.fin:
        cmdline = cmdline + ' -fin'
    case 'sampling:learn':
      cmdline = cmdline + f' sameq {args.e} {args.d} {getPath(args.aut)}'
    case 'sampling:include':
      cmdline = cmdline + f' include2 {args.e} {args.d} {args.k} {getPath(args.aut_first)} {getPath(args.aut_second)}'
    case 'congruence:include':
      cmdline = cmdline + f' include3 {args.aut_first} {args.aut_second}'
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
  if args.out:
    cmdline = cmdline + f' -out {getPath(args.out)}'
  if args.p:
    cmdline = cmdline + f' -p {args.p}'
  if args.par:
    cmdline = cmdline + ' -par'
  if args.rev:
    cmdline = cmdline + ' -rev'
  if args.sim:
    cmdline = cmdline + ' -sim'
  if args.spot:
    cmdline = cmdline + ' -spot'
  if args.v:
    cmdline = cmdline + f' -v {min(2,args.v)}'
  if args.wdba_limit:
    cmdline = cmdline + ' -wdba'
  if args.wdba_leading:
    cmdline = cmdline + ' -wdba2'
  cmdline = cmdline + '; cd ..'
  return cmdline

if __name__ == '__main__':
 
  main_parser = argparse.ArgumentParser(description='Learning different types of automata')
  
  subparsers = main_parser.add_subparsers(title='engine', dest='engine', description="specific engine to be used")

  getDfaminerParser(subparsers)

  getDecomposedParser(subparsers)

  getRollParser(subparsers)  
  
  generalArgs = main_parser.parse_args()

  match generalArgs.engine:
    case 'dfaminer':
      cmdline = getDfaminerCommandline(generalArgs)
    case 'decomposed':
      cmdline = getDecomposedCommandline(generalArgs)
    case 'roll':
      cmdline = getRollCommandline(generalArgs)
  os.system(cmdline)