"""Brazilian identification validation, independent of public identity keys."""
import re
from fastapi import HTTPException


def validate_document(value,kind):
    digits=re.sub(r'[^0-9]','',value)
    length=11 if kind=='cpf' else 14
    if len(digits)!=length or len(set(digits))==1:
        raise HTTPException(422,'Documento inválido.')
    body=digits[:-2]
    for index in range(2):
        if kind=='cpf':
            weights=list(range(len(body)+1,1,-1))
        else:
            weights=([5,4,3,2,9,8,7,6,5,4,3,2] if index==0 else [6,5,4,3,2,9,8,7,6,5,4,3,2])
        remainder=sum(int(d)*weight for d,weight in zip(body,weights))%11
        expected=0 if remainder<2 else 11-remainder
        if expected!=int(digits[len(body)]):
            raise HTTPException(422,'Documento inválido.')
        body+=str(expected)
    return digits
