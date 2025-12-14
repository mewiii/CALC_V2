#!/usr/bin/env python

"""
-----------------------------------------------------------------------------
calc.py

A simple calculator with variables.   This is from O'Reilly's
"Lex and Yacc", p. 63.

Class-based example contributed to PLY by David McNab
-----------------------------------------------------------------------------

-----------------------------------------------------------------------------
Updates by Deanna M. Wilborne
    2024-07-27
        * added ctrl-c handling to the interpreter REPL
        * created the yacc_obj field for holding the yacc parser object
    2024-04-29
        * # noinspection PyMethodMayBeStatic added to methods that look static
        * renamed debugfile to debug_file
        * # noinspection SpellCheckingInspection added where needed
        * # noqa added to __init__() for exception handling to supress warning
        * # noinspection PyPep8Naming added where needed
        * single quoted document strings converted to triple quoted
-----------------------------------------------------------------------------
"""

import signal
import sys

import Stack
import ply.lex as lex
import ply.yacc as yacc
import os
from AST import AST
from Stack import Stack

# from icecream import ic  # 2024-07-27, DMW, useful for debugging


class Parser:
    """
    Base class for a lexer/parser that has the rules defined as methods
    """
    tokens = ()
    precedence = ()
    repl_prompt: str = None
    yacc_obj: yacc = None
    lexer: lex = None

    def __init__(self, lexer_debug=False, **kw):
        self.debug = kw.get('debug', False)
        self.debug = kw.get('write_tables', False)
        self.run_parser_debug = False
        self.lexer_debug = lexer_debug
        self.names = {}
        self.AST = None
        self.eval_stack = None

        try:
            modname = os.path.split(os.path.splitext(__file__)[0])[
                1] + "_" + self.__class__.__name__
        # 2024-04-29, DMW, TODO: figure out the appropriate exceptions to handle and narrow
        except:  # noqa
            modname = "parser" + "_" + self.__class__.__name__
        self.debug_file = modname + ".dbg"
        # print self.debug_file

        # Build the lexer and parser
        self.lexer = lex.lex(module=self, debug=self.lexer_debug)
        self.yacc_obj = yacc.yacc(module=self,
                                  debug=self.debug,
                                  debugfile=self.debug_file)

    # evaluate AST
    def evaluate_ast(self, ast: AST = None) -> None:
        if ast is None:
            ast = self.AST

        def process_children(ast_children):
            for child in ast_children:
                descend_ast(child)

        def descend_ast(node: AST):
            # print("node name: {}".format(node.name))

            if node.name in ["stmt", "expr"]:
                process_children(node.children)
            elif node.name == "number":
                self.eval_stack.push(node.value)
            elif node.name == "binop_expr":
                process_children(node.children)
                rhs = self.eval_stack.pop()
                lhs = self.eval_stack.pop()
                if node.value == "+":
                    self.eval_stack.push(lhs + rhs)
                elif node.value == "*":
                    self.eval_stack.push(lhs * rhs)
                elif node.value == "/":
                    self.eval_stack.push(lhs / rhs)
                elif node.value == "-":
                    self.eval_stack.push(lhs - rhs)
                elif node.value == "**":
                    self.eval_stack.push(lhs ** rhs)
                elif node.value == "%":
                    self.eval_stack.push(lhs % rhs)
                elif node.value == "//":
                    self.eval_stack.push(lhs // rhs)

        descend_ast(ast)

    # noinspection PyMethodMayBeStatic
    def run(self):
        def signal_handler(sig, frame):
            sys.exit(0)

        signal.signal(signal.SIGINT, signal_handler)

        self.eval_stack = Stack()

        while True:
            try:
                s = input(self.repl_prompt)
            except EOFError:
                break
            if not s:
                continue

            if self.lexer_debug:
                self.lexer.input(s)
                while True:
                    tok = self.lexer.token()
                    if not tok:
                        break  # No more input
                    print(tok)

            self.run_parser_debug = False
            self.yacc_obj.parse(s, debug=self.run_parser_debug)
            # AST.render_tree(self.AST)  # show the parse tree
            self.evaluate_ast(self.AST)
            # print(self.eval_stack.stack)
            print(self.eval_stack.pop())

            # if self.debug:
            #     AST.render_tree(self.AST)

            # print(self.stack.pop())


class Interpreter(Parser):

    def __init__(self, repl_prompt: str = "Ready >", lexer_debug=False, parser_debug=False):
        super().__init__(lexer_debug, debug=parser_debug, write_tables=True)
        self.repl_prompt = repl_prompt

    # noinspection SpellCheckingInspection
    tokens = (
        'NAME', 'NUMBER',
        'PLUS', 'MINUS', 'EXP', 'TIMES', 'DIVIDE', 'EQUALS', 'MOD', 'INTDIV',
        'LPAREN', 'RPAREN',
    )

    # Tokens

    t_PLUS = r'\+'
    t_MINUS = r'-'
    t_EXP = r'\*\*'
    t_TIMES = r'\*'
    t_DIVIDE = r'/'
    t_MOD = r'\%'
    t_EQUALS = r'='
    # noinspection SpellCheckingInspection
    t_LPAREN = r'\('
    t_INTDIV = r'//'
    # noinspection SpellCheckingInspection
    t_RPAREN = r'\)'
    t_NAME = r'[a-zA-Z_][a-zA-Z0-9_]*'

    # noinspection PyPep8Naming
    # noinspection PyMethodMayBeStatic
    # def t_NUMBER(self, t):
    #     r"""\d+"""
    #     try:
    #         t.value = int(t.value)
    #     except ValueError:
    #         print("Integer value too large %s" % t.value)
    #         t.value = 0
    #     # print "parsed number %s" % repr(t.value)
    #     return t

    # 2021-05-29, DMW, helper function create a Python int or float as needed
    # noinspection PyMethodMayBeStatic
    def str_to_num(self, s):
        ans = 0

        try:
            ans = int(s)
        except ValueError:
            ans = float(s)

        return ans

    # noinspection PyPep8Naming
    # noinspection PySingleQuotedDocstring
    def t_NUMBER(self, t):
        r'[0-9]*\.?[0-9]+([eE][-+]?[0-9]+)?'  # 2024-02-14, DMW, we'll save floating point for later
        # https://www.regular-expressions.info/floatingpoint.html
        # r'\d+'  # original regular expression -- allow integers only

        t.value = self.str_to_num(t.value)  # int(t.value)

        return t

    t_ignore = " \t"

    # noinspection PyMethodMayBeStatic
    def t_newline(self, t):
        r"""\n+"""
        t.lexer.lineno += t.value.count("\n")

    # noinspection PyMethodMayBeStatic
    def t_error(self, t):
        print("Illegal character '%s'" % t.value[0])
        t.lexer.skip(1)

    # Parsing rules

    # noinspection SpellCheckingInspection
    precedence = (
        ('left', 'PLUS', 'MINUS'),
        ('left', 'TIMES', 'DIVIDE', 'MOD', 'INTDIV'),
        ('left', 'EXP'),
        ('right', 'UMINUS'),
    )

    def p_statement_assign(self, p):
        """statement : NAME EQUALS expression"""
        self.names[p[1]] = p[3]

    # noinspection PyMethodMayBeStatic
    def p_statement_expr(self, p):
        """statement : expression"""
        # print(p[1])
        self.AST = AST("stmt", children=[p[1]])

    # noinspection SpellCheckingInspection
    # noinspection PyMethodMayBeStatic
    def p_expression_binop(self, p):
        """
        expression : expression PLUS expression
                   | expression MINUS expression
                   | expression TIMES expression
                   | expression DIVIDE expression
                   | expression EXP expression
                   | expression MOD expression
                   | expression INTDIV expression
        """
        # print [repr(p[i]) for i in range(0,4)]
        # if p[2] == '+':
        #     p[0] = p[1] + p[3]
        # elif p[2] == '-':
        #     p[0] = p[1] - p[3]
        # elif p[2] == '*':
        #     p[0] = p[1] * p[3]
        # elif p[2] == '/':
        #     p[0] = p[1] / p[3]
        # elif p[2] == '**':
        #     p[0] = p[1] ** p[3]
        p[0] = AST("binop_expr", value=p[2], children=[p[1], p[3]])

    # noinspection PyMethodMayBeStatic
    # noinspection SpellCheckingInspection
    def p_expression_uminus(self, p):
        """expression : MINUS expression %prec UMINUS"""
        # p[0] = -p[2]
        p[0] = AST("uminus", children=[p[2]])

    # noinspection SpellCheckingInspection
    # noinspection PyMethodMayBeStatic
    def p_expression_group(self, p):
        """expression : LPAREN expression RPAREN"""
        # p[0] = p[2]
        # p[0] = AST("expr", children=[p[2]])
        p[0] = p[2]

    # noinspection PyMethodMayBeStatic
    def p_expression_number(self, p):
        """expression : NUMBER"""
        # p[0] = p[1]
        p[0] = AST("number", value=p[1])

    def p_expression_name(self, p):
        """expression : NAME"""
        try:
            p[0] = self.names[p[1]]
        except LookupError:
            print("Undefined name '%s'" % p[1])
            p[0] = 0

    # noinspection PyMethodMayBeStatic
    def p_error(self, p):
        if p:
            print("Syntax error at '%s'" % p.value)
        else:
            print("Syntax error at EOF")


if __name__ == '__main__':
    calc = Interpreter(repl_prompt="Calc >", lexer_debug=False, parser_debug=True)
    # ic(calc.yacc_obj)  # show yacc_obj created
    calc.run()
