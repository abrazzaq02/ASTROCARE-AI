import argparse,json
from adapters import DATASETS, download_bidmc_sample,process_bidmc_numerics,process_wesad_subject,process_sleep_edf_annotation
p=argparse.ArgumentParser(description='Selective, provenance-preserving research dataset importer')
s=p.add_subparsers(dest='command',required=True)
s.add_parser('catalog')
a=s.add_parser('download-bidmc');a.add_argument('--record',default='01');a.add_argument('--allow-network',action='store_true')
a=s.add_parser('process-bidmc');a.add_argument('csv_file')
a=s.add_parser('process-wesad');a.add_argument('pickle_file');a.add_argument('--subject',required=True)
a=s.add_parser('process-sleep');a.add_argument('hypnogram_edf')
args=p.parse_args()
if args.command=='catalog':output=DATASETS
elif args.command=='download-bidmc':output=download_bidmc_sample(args.record,args.allow_network)
elif args.command=='process-bidmc':output=process_bidmc_numerics(args.csv_file)
elif args.command=='process-wesad':output=process_wesad_subject(args.pickle_file,args.subject)
else:output=process_sleep_edf_annotation(args.hypnogram_edf)
print(json.dumps(output,indent=2))
