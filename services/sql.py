import aiosqlite

class DataBase:

    def __init__(self, db_file):
        self.db_file = db_file

    async def add_user(self, user_id, username, full_name):
        async with aiosqlite.connect(self.db_file) as db:
            await db.execute(
                """INSERT INTO users (user_id, username, full_name) VALUES (?, ?, ?)""",
                (user_id, username, full_name)
            )
            await db.commit()

    async def get_user(self, user_id):
        async with aiosqlite.connect(self.db_file) as db:
            cursor = await db.execute("""SELECT user_id FROM users WHERE user_id=?""", (user_id,))
            return await cursor.fetchone()

    async def is_admin(self, user_id):
        async with aiosqlite.connect(self.db_file) as db:
            cursor = await db.execute("""SELECT user_id FROM admins WHERE user_id=?""", (user_id,))
            return await cursor.fetchone()

    async def get_interval(self):
        async with aiosqlite.connect(self.db_file) as db:
            cursor = await db.execute("""SELECT value FROM interval""")
            return await cursor.fetchone()

    async def edit_interval(self, value):
        async with aiosqlite.connect(self.db_file) as db:
            await db.execute("""UPDATE interval SET value=(?)""", (value,))
            await db.commit()

    async def get_words(self):
        async with aiosqlite.connect(self.db_file) as db:
            cursor = await db.execute("""SELECT * FROM words""")
            return await cursor.fetchall()

    async def add_word(self, value):
        async with aiosqlite.connect(self.db_file) as db:
            await db.execute(
                """INSERT INTO words (value) VALUES (?)""",
                (value, )
            )
            await db.commit()

    async def delete_words(self, id):
        async with aiosqlite.connect(self.db_file) as db:
            await db.execute("""DELETE FROM words WHERE id=(?)""", (id,))
            await db.commit()

    async def get_link(self):
        async with aiosqlite.connect(self.db_file) as db:
            cursor = await db.execute("""SELECT * FROM link""")
            return await cursor.fetchall()

    async def add_link(self, value):
        async with aiosqlite.connect(self.db_file) as db:
            await db.execute(
                """INSERT INTO link (value) VALUES (?)""",
                (value, )
            )
            await db.commit()

    async def delete_link(self, id):
        async with aiosqlite.connect(self.db_file) as db:
            await db.execute("""DELETE FROM link WHERE id=(?)""", (id,))
            await db.commit()