def conversions(rows):
    # Observed transitions only; never infer missing intermediate stages.
    histories={}
    for id,kind,status in rows:
        histories.setdefault((id,kind),[]).append(status.strip().lower())
    stages={"recruiter":("contacted","replied","interview","offer"),"consulting":("lead","discussion","proposal","engagement"),"conference":("discovered","submitted","accepted","delivered")}
    result=[]
    for kind,steps in stages.items():
        for a,b in zip(steps,steps[1:]):
            eligible=[h for (_,k),h in histories.items() if k==kind and a in h]
            converted=sum(b in h[h.index(a)+1:] for h in eligible)
            result.append({"kind":kind,"from":a,"to":b,"eligible":len(eligible),"converted":converted,"rate":100*converted/len(eligible) if eligible else None})
    return result
