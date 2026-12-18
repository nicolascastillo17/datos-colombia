-- Capa curada `macro` (ADR 0002). Idempotente; aplicar con `aplicar-sql`.
-- Catálogo de series publicables + vistas por indicador para los tableros.
-- Nombres y unidades: docs/FUENTES.md. Las vistas kpi.* son las que lee Evidence.

CREATE TABLE IF NOT EXISTS macro.catalogo_series (
    serie_id     text PRIMARY KEY,
    fuente       text NOT NULL,
    nombre       text NOT NULL,
    unidad       text NOT NULL,
    frecuencia   text NOT NULL,
    tema         text NOT NULL,   -- macro | sentimiento | vida
    publicable   boolean NOT NULL DEFAULT true,
    nota         text
);

INSERT INTO macro.catalogo_series (serie_id, fuente, nombre, unidad, frecuencia, tema, nota) VALUES
  ('tpm:IRCBRM01.PA',                'banrep', 'Tasa de política monetaria',             '% anual',        'diaria',  'macro', 'Tasa de intervención del Banco de la República'),
  ('trm:CCSP.COP',                   'banrep', 'TRM (COP por USD)',                      'COP',            'diaria',  'macro', 'Tasa representativa del mercado'),
  ('ibr:IRIBRM00.ER',                'banrep', 'IBR overnight (efectiva anual)',          '% E.A.',         'diaria',  'macro', NULL),
  ('ibr:IRIBRM01.ER',                'banrep', 'IBR 1 mes (efectiva anual)',              '% E.A.',         'diaria',  'macro', NULL),
  ('ibr:IRIBRM03.ER',                'banrep', 'IBR 3 meses (efectiva anual)',            '% E.A.',         'diaria',  'macro', NULL),
  ('ibr:IRIBRM06.ER',                'banrep', 'IBR 6 meses (efectiva anual)',            '% E.A.',         'diaria',  'macro', NULL),
  ('dtf:IRGBRM03.PA',                'banrep', 'DTF 90 días',                             '% anual',        'diaria',  'macro', 'Vigencia semanal: la última fecha puede ser futura'),
  ('uvr:RVU.CRVU',                   'banrep', 'UVR (valor)',                             'COP',            'diaria',  'macro', 'Publicada por adelantado ~3 semanas'),
  ('uvr:RVU.APC',                    'banrep', 'UVR (variación anual)',                   '%',              'diaria',  'macro', NULL),
  ('colcap:SP.IX',                   'banrep', 'Índice COLCAP (fin de mes)',              'puntos',         'mensual', 'macro', NULL),
  ('agregados_monetarios:M1.N.COP',  'banrep', 'M1 (saldo)',                              'millones COP',   'mensual', 'macro', 'Verificar múltiplo en docs/FUENTES.md'),
  ('agregados_monetarios:M3.N.COP',  'banrep', 'M3 (saldo)',                              'millones COP',   'mensual', 'macro', 'Verificar múltiplo en docs/FUENTES.md'),
  ('tes:IRGBRY01.PT',                'banrep', 'TES 1 año (tasa cero cupón)',             '%',              'mensual', 'macro', NULL),
  ('tes:IRGBRY05.PT',                'banrep', 'TES 5 años (tasa cero cupón)',            '%',              'mensual', 'macro', NULL),
  ('tes:IRGBRY10.PT',                'banrep', 'TES 10 años (tasa cero cupón)',           '%',              'mensual', 'macro', NULL),
  ('NY.GDP.MKTP.KD.ZG',              'banco_mundial', 'Crecimiento del PIB',              '% anual',        'anual',   'macro', 'WDI'),
  ('FP.CPI.TOTL.ZG',                 'banco_mundial', 'Inflación (IPC, promedio anual)',  '% anual',        'anual',   'macro', 'WDI; la mensual del DANE está pendiente'),
  ('SL.UEM.TOTL.ZS',                 'banco_mundial', 'Desempleo (estimación OIT)',       '% fuerza laboral','anual',  'vida',  'WDI'),
  ('SI.POV.GINI',                    'banco_mundial', 'Índice de Gini',                   'índice 0-100',   'anual',   'vida',  'WDI'),
  ('SI.POV.NAHC',                    'banco_mundial', 'Pobreza monetaria (línea nacional)','% población',   'anual',   'vida',  'WDI'),
  ('NY.GDP.PCAP.KD',                 'banco_mundial', 'PIB per cápita (USD constantes)',  'USD',            'anual',   'macro', 'WDI')
ON CONFLICT (serie_id) DO UPDATE
SET nombre = EXCLUDED.nombre, unidad = EXCLUDED.unidad, frecuencia = EXCLUDED.frecuencia,
    tema = EXCLUDED.tema, nota = EXCLUDED.nota;

-- Observaciones publicables con nombre legible. Excluye fechas futuras
-- (UVR/DTF adelantadas) para que "último valor" sea el vigente hoy.
CREATE OR REPLACE VIEW macro.observaciones AS
SELECT o.fuente, o.serie_id, c.nombre, c.unidad, c.frecuencia, c.tema,
       o.fecha, o.valor, o.extraido_en
FROM raw_series.observaciones o
JOIN macro.catalogo_series c USING (serie_id)
WHERE c.publicable AND o.valor IS NOT NULL AND o.fecha <= CURRENT_DATE;

-- Último valor y variación por serie (para tarjetas de resumen).
CREATE OR REPLACE VIEW kpi.ultimo_valor AS
WITH ordenado AS (
    SELECT serie_id, nombre, unidad, frecuencia, tema, fecha, valor,
           lag(valor) OVER (PARTITION BY serie_id ORDER BY fecha) AS valor_anterior,
           lag(fecha) OVER (PARTITION BY serie_id ORDER BY fecha) AS fecha_anterior,
           row_number() OVER (PARTITION BY serie_id ORDER BY fecha DESC) AS rn
    FROM macro.observaciones
)
SELECT serie_id, nombre, unidad, frecuencia, tema, fecha, valor,
       valor_anterior, fecha_anterior,
       valor - valor_anterior AS variacion,
       CASE WHEN valor_anterior <> 0 THEN (valor / valor_anterior - 1) * 100 END AS variacion_pct
FROM ordenado WHERE rn = 1;

-- Serie mensual (último dato de cada mes) para gráficas largas sin ruido diario.
CREATE OR REPLACE VIEW kpi.serie_mensual AS
SELECT DISTINCT ON (serie_id, date_trunc('month', fecha))
       serie_id, nombre, unidad, tema,
       date_trunc('month', fecha)::date AS mes, fecha, valor
FROM macro.observaciones
ORDER BY serie_id, date_trunc('month', fecha), fecha DESC;

-- Serie anual (último dato del año) para indicadores del Banco Mundial y comparaciones largas.
CREATE OR REPLACE VIEW kpi.serie_anual AS
SELECT DISTINCT ON (serie_id, extract(year FROM fecha))
       serie_id, nombre, unidad, tema,
       extract(year FROM fecha)::int AS anio, fecha, valor
FROM macro.observaciones
ORDER BY serie_id, extract(year FROM fecha), fecha DESC;

-- Frescura por fuente (para la nota "fecha de corte" de cada tablero).
CREATE OR REPLACE VIEW kpi.frescura AS
SELECT fuente, max(fecha) AS ultima_fecha, max(extraido_en) AS ultima_extraccion, count(*) AS filas
FROM raw_series.observaciones GROUP BY fuente;
