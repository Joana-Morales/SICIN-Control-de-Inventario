-- Reportes funcionales. Ejecutar: runghc funcional/Reportes.hs
-- Recibe líneas desde stdin: precio_centavos,existencias,minimo
-- Evita efectos secundarios en las funciones de cálculo.

import Data.List (foldl')
import Data.Maybe (mapMaybe)
import Text.Read (readMaybe)

data Producto = Producto
  { precio :: Integer
  , stock  :: Integer
  , minimo :: Integer
  } deriving (Show)

separar :: Char -> String -> [String]
separar _ [] = [""]
separar c (x:xs)
  | x == c    = "" : separar c xs
  | otherwise = let (p:ps) = separar c xs in (x:p) : ps

leerProducto :: String -> Maybe Producto
leerProducto linea = case mapM readMaybe (separar ',' linea) of
  Just [p,s,m] | p >= 0 && s >= 0 && m >= 0 -> Just (Producto p s m)
  _ -> Nothing

valorInventario :: [Producto] -> Integer
valorInventario = foldl' (\acc p -> acc + precio p * stock p) 0

unidadesTotales :: [Producto] -> Integer
unidadesTotales = sum . map stock

productosAgotados :: [Producto] -> [Producto]
productosAgotados = filter ((== 0) . stock)

productosBajos :: [Producto] -> [Producto]
productosBajos = filter (\p -> stock p > 0 && stock p <= minimo p)

reporte :: [Producto] -> [(String, Integer)]
reporte ps =
  [ ("productos", fromIntegral (length ps))
  , ("unidades", unidadesTotales ps)
  , ("valor_centavos", valorInventario ps)
  , ("agotados", fromIntegral (length (productosAgotados ps)))
  , ("bajos", fromIntegral (length (productosBajos ps)))
  ]

main :: IO ()
main = do
  contenido <- getContents
  let productos = mapMaybe leerProducto (lines contenido)
  mapM_ (\(clave, valor) -> putStrLn (clave ++ "=" ++ show valor)) (reporte productos)
