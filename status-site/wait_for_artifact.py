#!/usr/bin/env python3
"""Bounded visibility gate for the exact Pages artifact uploaded by this attempt."""
import argparse,json,os,time,urllib.request


def wait_for_artifact(fetch,name,*,attempts=12,pause=time.sleep):
    for attempt in range(attempts):
        matches=[a for a in fetch()['artifacts'] if a['name']==name and not a.get('expired',False)]
        if len(matches)==1:return matches[0]['id']
        if len(matches)>1:raise RuntimeError('Multiple current-attempt Pages artifacts; refusing ambiguous deployment')
        if attempt+1<attempts:pause(2)
    raise TimeoutError('Current-attempt Pages artifact not visible within the bounded polling window')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--name',required=True);args=parser.parse_args()
    url=os.environ.get('GITHUB_API_URL','https://api.github.com')+'/repos/'+os.environ['GITHUB_REPOSITORY']+'/actions/runs/'+os.environ['GITHUB_RUN_ID']+'/artifacts?per_page=100'
    def fetch():
        request=urllib.request.Request(url,headers={'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Accept':'application/vnd.github+json','User-Agent':'Libre-Canvas-status'})
        with urllib.request.urlopen(request,timeout=3) as response:return json.load(response)
    identifier=wait_for_artifact(fetch,args.name)
    print('Pages artifact visible:',args.name,'id',identifier)

if __name__=='__main__':main()
