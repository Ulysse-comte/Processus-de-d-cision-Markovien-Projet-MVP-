grammar gram;

program
    : defstates defactions transitions EOF
    ;

defstates : statesreward | statesnoreward;
defactions : ACTIONS ID (',' ID)* ';';

statesreward : STATESREWARD ID ':' INT (',' ID ':' INT)* ';';
statesnoreward : STATESNOREWARD ID (',' ID)* ';';

transitions : trans (trans)* ;
            

trans : transact | transnoact;

transact : ID '[' ID ']' FLECHE INT ':' ID 
    ('+' INT ':' ID)* ';';
transnoact : ID FLECHE INT ':' ID 
    ('+' INT ':' ID)* ';'
;

STATESREWARD : 'Statesreward';
STATESNOREWARD : 'Statesnoreward';
ACTIONS : 'Actions' ;
TRANSITION : 'transition' ;
DPOINT : ':' ;
FLECHE : '->';
SEMI : ';' ;
VIRG : ',';
PLUS : '+';
LCROCH : '[' ;
RCROCH : ']' ;

INT : [0-9]+ ;
ID: [a-zA-Z_][a-zA-Z_0-9]* ;
WS: [ \t\n\r\f]+ -> skip ;





