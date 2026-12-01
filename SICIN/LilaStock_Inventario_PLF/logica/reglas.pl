% Reglas del negocio. swipl -q -s logica/reglas.pl -g "validar_venta(3,2)" -t halt
% Resultado esperado: AUTORIZADA

puede_vender(Existencias, Cantidad) :-
    integer(Existencias),
    integer(Cantidad),
    Existencias >= 0,
    Cantidad > 0,
    Existencias >= Cantidad.

estado_producto(Existencias, _, agotado) :-
    Existencias =:= 0, !.
estado_producto(Existencias, Minimo, bajo) :-
    Existencias > 0,
    Existencias =< Minimo, !.
estado_producto(_, _, disponible).

validar_venta(Existencias, Cantidad) :-
    ( puede_vender(Existencias, Cantidad)
    -> write('AUTORIZADA')
    ;  write('RECHAZADA')
    ).

consultar_estado(Existencias, Minimo) :-
    estado_producto(Existencias, Minimo, Estado),
    write(Estado).

% Clasificacion MASIVA para alertas, Prolog real.
% Entrada stdin: id,existencias,minimo (una linea por producto).
% Salida stdout: id,agotado | id,bajo | id,disponible.
:- use_module(library(readutil)).

consultar_estados :-
    read_line_to_string(user_input, Linea),
    ( Linea == end_of_file -> true
    ; ( split_string(Linea, ",", " \t\r", [IdS, StockS, MinS]),
        number_string(Id, IdS),
        number_string(Stock, StockS),
        number_string(Min, MinS),
        integer(Id), integer(Stock), integer(Min),
        Stock >= 0, Min >= 0
      -> estado_producto(Stock, Min, Estado),
         format('~d,~w~n', [Id, Estado])
      ;  true
      ),
      consultar_estados
    ).
