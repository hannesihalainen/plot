# mapping instance names to families


def match(s, g):
    if not s.startswith(g[0]): return False
    if not s.endswith(g[-1]): return False
    try:
        i = len(g[0])
        for p in g[1:-1]:
            i = s.index(p, i)+len(p)
        return i+len(g[-1])<=len(s)
    except ValueError: return False
    
fmaps = [ 
    {
# PBO files
    "max-clique-coloring" : [["","clique-coloring-max-clique-n=",""]],
    "max-clique-coloring-weighted" : [["","clique-coloring-max-clique-weighted-n=",""]],
    "Scheduling" : [["","-apr-may.opb",""],["","-aug-sep.opb",""],["","-jul-aug.opb",""],["","-jun-jul.opb",""],["","-may-jun.opb",""],],
    "10orplus+9orless" : [["", "/10orplus", ""], ["", "/9orless", ""]],
    "caixa" : [["", "/caixa", ""]],
    "rand.*list" : [["", "rand.", "list", ""]],
    "BA" : [["", "/BA/", ""]],
    "NG" : [["", "/NG/", ""]],
    "BioRepair" : [["", "/BioRepair/", ""]],
    "Metro" : [["", "/Metro/", ""]],
    "ShiftDesign" : [["", "/ShiftDesign/", ""]],
    "Timetabling" : [["", "/Timetabling/", ""]],
    "EmployeeScheduling" : [["", "/EmployeeScheduling/", ""]],
     "MANETs" : [["", "/zahidi/IC/", ""], ["", "/zahidi/Multihop/", ""], ["", "/zahidi/Large/", ""], ["", "/zahidi/Base/", ""], ["", "/zahidi/MH+IC/", ""]],
    "area_*" : [["", "/area_", ""]],
    "trarea_*" : [["", "/trarea_ac/" ,""]],
    "aries-da_nrp" : [["", "aries-da_nrp", ""]],
    "bsg" : [["", "/manquinho/bsg/", ""]],
    "mis+mds" : [["", "/manquinho/mis/", ""], ["", "/manquinho/mds/", ""]],
    "course-ass" : [["", "/course-ass/", ""]],
    "decomp" : [["", "/decomp/", ""]],
    "Netlib/data" : [["", "/ftp.netlib.org/", ""]],
    "dt-problems" : [["", "/dt-problems/", ""]],
    "domset" : [["", "/domset/", ""]],
    "factorization" : [["", "/factor/", ""]],
    "factorization/mod-B" : [["", "/factor-mod-B/", ""]],
    "featureSubscription" : [["", "/featureSubscription/", ""]],
    "frb" : [["", "/frb", ""]],
    "fctp" : [["", "/fctp/", ""]],
    "flexray" : [["", "/flexray/", ""]],
    "fome" : [["", "/fome/", ""]],
    "haplotype:graca" : [["", "/graca/", ""]],
    "haplotype:haplotype" : [["", "/haplotype/", ""]],
    "golomb" : [["", "/golomb-rulers/", ""], ["", "/bounded_golomb_rulers/", ""]],
    "garden" : [["", "/garden/", ""]],
    "hw" : [["", "/hw32/", ""], ["", "/hw64/", ""], ["", "/hw128/", ""]],
    "PSPLib-job-scheduling" : [["", "/j30opt/", ""], ["", "/j60opt/", ""], ["", "/j90opt/", ""], ["", "/j120opt/", ""]],
    "Keeloq-TASCA" : [["", "/keeloq_tasca_instances/", ""]],
    "kullmann" : [["", "/kullmann/", ""]],
    "lion9-single-obj" : [["", "lion9-single-obj/", ""]],
    "logic-synthesis" : [["", "/logic-synthesis/", ""], ["", "/logic_synthesis/", ""]],
    "miplib:neos" : [["", "/miplib-unpacked/", "-neos", ""],  ["", "/MIPLIB/", "-neos", ""]],
    "market-split" : [["", "/market-split/", ""]],
    "opb:graphpart" : [["", "/opb/graphpart", ""], ["", "/opb/normalized-graphpart", ""]],
    "opb:autocorr_bern" : [["", "/opb/autocorr_bern", ""], ["", "/opb/normalized-autocorr_bern", ""]],
    "opb:sporttournament": [["", "/opb/sporttournament", ""], ["", "/opb/normalized-sporttournament", ""]],
    "opb:edgecross" : [["", "/opb/edgecross", ""], ["", "/opb/normalized-edgecross", ""]],
    "opb:pb" : [["", "/opb/pb", ""], ["", "/opb/normalized-pb", ""]],
    "opb:faclay" : [["", "/opb/faclay", ""], ["", "/opb/normalized-faclay", ""]],
    "opb:other" : [["", "/opb/cardq", ""], ["", "/opb/qap", ""], ["", "/opb/crossdock", ""], ["", "/opb/hmittelman", ""],
                   ["", "/opb/normalized-cardq", ""], ["", "/opb/normalized-qap", ""], ["", "/opb/normalized-crossdock", ""], ["", "/opb/normalized-hmittelman", ""],
    ],
    "primes:aim" : [["", "/primes-dimacs-cnf/", "-aim-", ""]],
    "primes:jnh" : [["", "/primes-dimacs-cnf/", "-jnh", ""]],
    "primes:ii" : [["", "/primes-dimacs-cnf/", "-ii", ""]],
    "primes:par" : [["", "/primes-dimacs-cnf/", "-par", ""]],
    "primes:other" : [["", "/primes-dimacs-cnf/", "-ssa", ""], ["", "/primes-dimacs-cnf/", "-f", ""], ["", "/primes-dimacs-cnf/", "-g", ""], ["", "/primes-dimacs-cnf/", "-hanoi", ""], ["", "/primes-dimacs-cnf/", "-bf", ""]],
    "routing" : [["", "/routing/", ""]],
    "radar" : [["", "/radar/", ""]],
    "synthesis-ptl-cmos" : [["","/synthesis-ptl-cmos-circuits/", ""]],
    "testset" : [["", "/testset/", ""]],
    "ttp" : [["", "/ttp/", ""]],
    "unibo" : [["", "/unibo/", ""]],
    "vtxcov" : [["", "/vtxcov/", ""]],
    "wnq" : [["", "/wnq/", ""]],
    
    ## Not in Pavels list:
    "KNAP" : [["", "KNAP/almost_strongly_correlated/", ""], ["", "KNAP/uncorrelated/", ""], ["", "KNAP/strongly_correlated/", ""], ["", "KNAP/subset_sum/", ""], ["", "KNAP/weakly_correlated_span/", ""], ["","KNAP/multiple_strongly_correlated/", ""], ["", "KNAP/profit_ceiling/", ""], ["", "KNAP/circle/", ""], ["", "KNAP/similar_weights/", ""], ["", "KNAP/uncorrelated_span", ""], ["", "KNAP/weakly_correlated/", ""], ["", "KNAP/inverse_strongly_correlated/", ""], ["", "KNAP/strongly_correlated_span/", ""]],
    "csit.fsu.edu" : [["", "/www.csit.fsu.edu/", ""]],
#    "plato.asu.edu" : [["", "/plato.asu.edu/", ""]],
    "heinz" : [["", "/heinz/", ""]],
    "areaDelay" : [["", "/areaDelay/", ""]],
    "from-mps" : [["", "from-mps/", ""]],
    "misc:missing" : [["", "pbo-missing-instances/", ""]]
    },
    
    {
    "miplib:other" : [["", "miplib-unpacked/", ""],  ["", "/MIPLIB/", ""],  ["", "/milp/", ""]],
    },
    ## PB instances from PB competitions
    {
    "lopes":[["", "normalized-PB11/DEC-LIN/lopes", ""]],
    "liu/dbst":[["","normalized-PB06/DEC-LIN/submitted-PB06/liu/dbst", ""]],
    "liu/vdw":[["","normalized-PB06/DEC-LIN/submitted-PB06/liu/vdw", ""]],
    "prestwich/armies":[["", "normalized-PB06/DEC-LIN/submitted-PB06/prestwich/armies", ""]],
    "prestwich/robin":[["", "normalized-PB06/DEC-LIN/submitted-PB06/prestwich/robin", ""]],
    "tsp":[["", "normalized-PB06/DEC-LIN/submitted-PB06/namasivayam/tsp", ""]],
    "wnqueen":[["", "normalized-PB06/DEC-LIN/submitted-PB06/namasivayam/wnqueen", ""]],
    "roussel/PH":[["", "normalized-PB06/DEC-LIN/submitted-PB06/roussel/normalized-pigeon", ""]],
    "sroussel/ShortestPathBA":[
        ["", "normalized-PB12/DEC-LIN/sroussel/ShortestPathBA", ""],
        ["", "normalized-PB12/DEC-LIN/sroussel/ShortestPathTate", ""],
    ],
    "sroussel/ShortestPathNG":[
        ["", "normalized-PB12/DEC-LIN/sroussel/ShortestPathNG", ""],
    ],
    "jXXoptScheduling":[
        ["","normalized-PB10/DEC-LIN/oliveras/j",""],
    ],
    "3col":[
        ["", "normalized-PB15eval/DEC-LIN/3COL", ""],
        ["", "normalized-PB16/DEC-LIN/elffers/Instances3col_OPB/", ""],
    ],
    "odd_grids":[
        ["", "normalized-PB16/DEC-LIN/elffers/EC_ODD_GRIDS/", ""],
        ["", "normalized-PB15eval/DEC-LIN/EC_ODD_GRIDS", ""],
    ],
    "rand.*list Upgradability":[
        ["", "normalized-PB16/DEC-LIN/elffers/EC_RANDOM_GRAPHS/", ""],
        ["", "normalized-PB16/DEC-LIN/elffers/rand6reg", ""],
    ],
    "ec_grids_fromcnf":[["", "normalized-PB15eval/DEC-LIN/ECGRID-FromCNF/", ""]],
    "manquiho":[["", "normalized-PB06/DEC-LIN/submitted-PB06/manquiho", ""]],
    "wallon": [
        ["", "normalized-PB25/DEC-LIN/wallon", ""],
        ["", "normalized-PB25/OPT-LIN/wallon", ""],
     ],
    "koops": [["", "normalized-PB25/DEC-LIN/koops", ""]],
    "proofcomplexity_card":[["", "normalized-PB15eval/DEC-LIN/ProofComplexity-Extracted-Cardinality-Constraints", ""]],
    "bitvector":[
        ["", "normalized-PB24/DEC-LIN/devriendt/bitvector_multiplication_selection/inequalities/", ""],
        ["", "normalized-PB24/DEC-LIN/devriendt/bitvector_multiplication_selection/equalities/", ""],
    ],
    "sumineq":[
        ["", "normalized-PB15eval/DEC-LIN/SUMINEQ", ""],
        ["", "normalized-PB24/DEC-LIN/nordstrom/CombinatorialBenchmarksPBsolvers/sumineq/", ""],
    ],
    "uclid_pp_benchmarks":[["", "normalized-PB06/DEC-LIN/web/uclid_pb_benchmarks", ""]],
    "ppp":[["", "normalized-PB06/DEC-LIN/web/www.ps.uni-sb.de/~walser/benchmarks/ppp-problems", ""]],
    "aloul/FPGA_SAT05":[["", "normalized-PB06/DEC-LIN/submitted-PB05/aloul/FPGA_SAT05", ""]],
    "hw-scheduling":[["", "normalized-PB15eval/DEC-LIN/pbfvmc-formulae/", ""]],
    "nord/subsetcard":[["", "normalized-PB24/DEC-LIN/nordstrom/CombinatorialBenchmarksPBsolvers/subsetcard/", ""]],
    "elf/subsetcard":[["", "normalized-PB16/DEC-LIN/elffers/subsetcard/", ""]],
    "nossum/SHA1":[["", "normalized-PB16/DEC-LIN/nossum/", ""]],
    "quimper/syncodes":[["", "normalized-PB16/DEC-LIN/quimper/SyncCodes/", ""]],
    "nord/comb":[
        ["","normalized-PB24/DEC-LIN/nordstrom/CombinatorialBenchmarksPBsolvers/even-colouring/", ""],
        ["","normalized-PB24/DEC-LIN/nordstrom/CombinatorialBenchmarksPBsolvers/extended-even-colouring/", ""],
        ["", "normalized-PB24/DEC-LIN/nordstrom/CombinatorialBenchmarksPBsolvers/php-original", ""],
        ["", "normalized-PB24/DEC-LIN/nordstrom/CombinatorialBenchmarksPBsolvers/php-exit", ""],
        ["", "normalized-PB24/DEC-LIN/nordstrom/CombinatorialBenchmarksPBsolvers/vertex-cover", ""],
        ["", "normalized-PB24/DEC-LIN/nordstrom/composed_pebbling_php_pyramid/dec", ""],
        
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/vertex_cover/",""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/dominating_set/", ""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/composed_pebbling_php_opt_pyramid/", ""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/comppebphp_pyrheight_equals_nholes", ""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/multverif/", ""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/maxcut/", ""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/evencolouring/", ""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/comppebvc/", ""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/linpeb/", ""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/CoreGuidedPB/injcomp/", ""],
    ],
    "nord/miplib":[
        ["", "normalized-PB24/DEC-LIN/nordstrom/MIPLIB01",""],
        ["", "normalized-PB24/OPT-LIN/nordstrom/MIPLIB01",""],
     ],
    "nord/vliew-nonlinear":[
        ["","normalized-PB24/DEC-LIN/nordstrom/vliew-nonlinear-d139f28/inequalities",""],
        ["","normalized-PB24/DEC-LIN/nordstrom/vliew-nonlinear-d139f28/equalities",""],
    ],
    "pett/SMTI":[
        ["", "normalized-PB24/OPT-LIN/pettersson/StableMatchings/SMTI/", ""],
    ],
    "pett/Kidney":[
        ["", "normalized-PB24/OPT-LIN/pettersson/StableMatchings/KidneyTransplantBenchmarks/", ""],
    ],
    "sroussel/benchMusee":[
        ["", "normalized-extraPB12/OPT-LIN/sroussel/benchsMusee/opb_Equals1_cod2", ""],
    ],
    "sakai/shogi":[
        ["", "normalized-PB25/OPT-LIN/sakai/dobutsu-shogi-master-PB25-20250424/", ""],
    ],
    "sakai/bnn":[
        ["", "normalized-PB25/OPT-LIN/sakai/PB25-bnn-verification-20250419/", ""],
    ],
    },
]
    

def get_family(path, testname=""):
    fp = path
    if testname:
        if len(path) and path[-1]=="/": fp=path+testname
        else:             fp=path+"/"+testname
    matches = 0
    family = path
    for mp in fmaps:
        for famil in mp:
            for p in mp[famil]:
                if match(fp, p):
                    if matches: print(family)
                    family = famil
                    matches += 1
        if matches>0:
            if matches > 1 :
                print(family)
                print("WARNING!", path, "matches to multiple families")
            break
    if matches == 0:
        if testname.startswith("clique-coloring-max-clique-n="):
            family="clique-coloring"
            #t=testname[29:-4].split("-t=")
            #print(testname, t)
            #family=t[0]
        print("WARNING!", path, "did not match")
    return family

