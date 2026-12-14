# MZ_Tiny
CMPSC 470 final project; Tiny(standard). Our language supports int and bool variables, declarations, assignments, if/else statements, while loops, and print statements. It includes arithmetic, comparison, and logical operators. Braces { } create blocks with their own scopes. 

The demo video link is in the report tab but this link also links to the demo for easier access.
Demo Link: https://www.kaltura.com/index.php/extwidget/preview/partner_id/2356971/uiconf_id/56368382/entry_id/1_i3n985xj/embed/auto

How to run the .tiny files:
python tiny.py tests/while_loop.tiny
python tiny.py tests/filename.tiny
 
How to print tokens, AST, bytecode:
python tiny.py tests/arithmetic.tiny --tokens 
python tiny.py tests/arithmetic.tiny --tree 
python tiny.py tests/arithmetic. Tiny --code
 
How to run the Tests:
python test.py
 
please note that the commands must run from the project folder.
