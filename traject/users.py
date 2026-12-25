from authsources.sources.mapping import DictSource, Fetch, Login


# In memory, for the example: a real application doesn't store the passwords
# as they are typed.
source = DictSource(
    {
        "ana": {"password": "ana", "edits": ("schema1",)},
        "bob": {"password": "bob", "edits": ("schema2",)},
    },
    title="Users",
    description="Each one edits some types of documents",
    actions=(Login, Fetch)
)
