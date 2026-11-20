"""Gate 0: validate the exact January artifact; optionally promote a .part file."""
import argparse, hashlib, json, os
from pathlib import Path
import pyarrow.parquet as pq

URL='https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet'
def verify(path):
    p=Path(path)
    if p.stat().st_size != 49961641:
        raise ValueError('Unexpected official artifact size')
    with p.open('rb') as stream:
        first = stream.read(4)
        stream.seek(-4, 2)
        if first != b'PAR1' or stream.read(4) != b'PAR1':
            raise ValueError('Missing Parquet markers')
        stream.seek(0)
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != 'c4d59da7bbc8abaeeeb1727947ee93d9891a71acb42854bd80db1571b2030510':
        raise ValueError('SHA-256 does not match the reviewed January 2024 artifact')
    pf = pq.ParquetFile(p)
    if pf.metadata.num_rows != 2964624 or not {'tpep_pickup_datetime','PULocationID'}.issubset(pf.schema_arrow.names):
        raise ValueError('Unexpected Parquet schema or row count')
    d=pf.read(columns=['tpep_pickup_datetime','PULocationID']).to_pandas()
    jan=d.tpep_pickup_datetime.ge('2024-01-01')&d.tpep_pickup_datetime.lt('2024-02-01')
    accepted=d.PULocationID.between(1,263)
    actual={'raw_rows':len(d),'january_rows':int(jan.sum()),'accepted_zone_rows':int((jan&accepted).sum()),'outside_january':int((~jan).sum()),'january_outside_zones':int((jan&~accepted).sum())}
    if list(actual.values()) != [2964624,2964606,2952588,18,12018]:
        raise ValueError(f"Population regression failed: {actual}")
    return dict(actual,source_url=URL,bytes=p.stat().st_size,sha256=digest,parquet_markers='PAR1/PAR1',metadata_rows=pf.metadata.num_rows)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--input',required=True);a.add_argument('--promote-to');args=a.parse_args()
    r=verify(args.input)
    if args.promote_to:
        Path(args.promote_to).parent.mkdir(parents=True,exist_ok=True);os.replace(args.input,args.promote_to)
    Path('outputs/phase2').mkdir(parents=True,exist_ok=True)
    Path('outputs/phase2/data_provenance.json').write_text(json.dumps(r,indent=2))
    print(json.dumps(r,indent=2))
