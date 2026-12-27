/* 1. Создание таблиц */
CREATE TABLE IF NOT EXISTS users (
    id serial PRIMARY KEY,
    login varchar(50) NOT NULL UNIQUE,
    password text NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id serial PRIMARY KEY,
    article varchar(30) NOT NULL UNIQUE,
    name varchar(100) NOT NULL,
    quantity integer NOT NULL CHECK (quantity >= 0),
    active boolean NOT NULL DEFAULT true
);

CREATE TABLE IF NOT EXISTS cart (
    user_id integer REFERENCES users(id) ON DELETE CASCADE,
    product_id integer REFERENCES products(id),
    quantity integer NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (user_id, product_id)
);

CREATE TABLE IF NOT EXISTS orders (
    id serial PRIMARY KEY,
    user_id integer REFERENCES users(id) ON DELETE SET NULL,
    created_at timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id integer REFERENCES orders(id),
    product_id integer REFERENCES products(id),
    quantity integer NOT NULL CHECK (quantity > 0),
    paid boolean NOT NULL DEFAULT false,
    PRIMARY KEY (order_id, product_id)
);

/* 2. Учётная запись кладовщика */
INSERT INTO users (login, password) VALUES ('kladovshik',
    'scrypt:32768:8:1$V3SrXXd4A5FZNdgf$682adc98909dd81bc6f8eb75af78e0fe759d131e3629293dd0bb93e9b6492d56a6335d1326c15001ea8b9dbbbbd01d0d7ed51be2d0045bace23be0f874f66f60')
ON CONFLICT (login) DO NOTHING;

/* 3. Заполнение товаров */
INSERT INTO products (article, name, quantity) VALUES
('BT-001', 'Холодильник двухкамерный', 9),
('BT-002', 'Холодильник компактный', 10),
('BT-003', 'Морозильная камера', 11),
('BT-004', 'Морозильный ларь', 12),
('BT-005', 'Стиральная машина 6 кг', 13),
('BT-006', 'Стиральная машина 8 кг', 14),
('BT-007', 'Сушильная машина', 15),
('BT-008', 'Посудомоечная машина 45 см', 16),
('BT-009', 'Посудомоечная машина 60 см', 17),
('BT-010', 'Электрическая плита', 18),
('BT-011', 'Газовая плита', 19),
('BT-012', 'Индукционная панель', 20),
('BT-013', 'Духовой шкаф', 21),
('BT-014', 'Микроволновая печь', 22),
('BT-015', 'Вытяжка кухонная', 23),
('BT-016', 'Мультиварка', 24),
('BT-017', 'Аэрогриль', 25),
('BT-018', 'Электрогриль', 26),
('BT-019', 'Тостер', 27),
('BT-020', 'Сэндвичница', 28),
('BT-021', 'Электрочайник', 29),
('BT-022', 'Термопот', 30),
('BT-023', 'Кофемашина', 8),
('BT-024', 'Кофеварка капельная', 9),
('BT-025', 'Кофемолка', 10),
('BT-026', 'Блендер погружной', 11),
('BT-027', 'Блендер стационарный', 12),
('BT-028', 'Миксер', 13),
('BT-029', 'Кухонный комбайн', 14),
('BT-030', 'Мясорубка', 15),
('BT-031', 'Соковыжималка', 16),
('BT-032', 'Хлебопечка', 17),
('BT-033', 'Йогуртница', 18),
('BT-034', 'Весы кухонные', 19),
('BT-035', 'Пылесос обычный', 20),
('BT-036', 'Пылесос вертикальный', 21),
('BT-037', 'Робот-пылесос', 22),
('BT-038', 'Пароочиститель', 23),
('BT-039', 'Утюг', 24),
('BT-040', 'Отпариватель', 25),
('BT-041', 'Парогенератор', 26),
('BT-042', 'Фен', 27),
('BT-043', 'Машинка для стрижки', 28),
('BT-044', 'Электробритва', 29),
('BT-045', 'Эпилятор', 30),
('BT-046', 'Увлажнитель воздуха', 8),
('BT-047', 'Очиститель воздуха', 9),
('BT-048', 'Вентилятор настольный', 10),
('BT-049', 'Вентилятор напольный', 11),
('BT-050', 'Обогреватель масляный', 12),
('BT-051', 'Конвектор', 13),
('BT-052', 'Тепловентилятор', 14),
('BT-053', 'Осушитель воздуха', 15),
('BT-054', 'Водонагреватель', 16),
('BT-055', 'Кондиционер мобильный', 17)
ON CONFLICT (article) DO NOTHING;
