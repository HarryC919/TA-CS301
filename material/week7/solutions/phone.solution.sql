-- The pair is the key: the same student may appear once per phone number.
CREATE TABLE StudentPhone (
    sid INTEGER REFERENCES Student (sid),
    phone TEXT NOT NULL,
    PRIMARY KEY (sid, phone)
);
