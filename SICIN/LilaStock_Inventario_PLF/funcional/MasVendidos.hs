-- Ranking funcional de los productos mas vendidos.
-- Ejecutar: runghc funcional/MasVendidos.hs
-- Entrada por stdin: producto_id,unidades_vendidas
-- Salida por stdout: producto_id,unidades_vendidas, mayor a menor

import Data.List (sortBy)
import Data.Maybe (mapMaybe)
import Text.Read (readMaybe)

separar :: Char -> String -> [String]
separar _ [] = [""]
separar c (x:xs)
  | x == c    = "" : separar c xs
  | otherwise = let (a:as) = separar c xs in (x:a) : as

leerFila :: String -> Maybe (Integer, Integer)
leerFila linea = case mapM readMaybe (separar ',' linea) of
  Just [ident, cantidad] | ident >= 0 && cantidad >= 0 -> Just (ident, cantidad)
  _ -> Nothing

comparar :: (Integer, Integer) -> (Integer, Integer) -> Ordering
comparar (idA, cantidadA) (idB, cantidadB) =
  case compare cantidadB cantidadA of
    EQ  -> compare idA idB
    res -> res

masVendidos :: [(Integer, Integer)] -> [(Integer, Integer)]
masVendidos = sortBy comparar . filter ((> 0) . snd)

formato :: (Integer, Integer) -> String
formato (ident, unidades) = show ident ++ "," ++ show unidades

main :: IO ()
main = do
  contenido <- getContents
  mapM_ (putStrLn . formato) (masVendidos (mapMaybe leerFila (lines contenido)))
