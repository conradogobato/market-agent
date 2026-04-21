from django.db import models


class Product(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    market = models.TextField()
    collected_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "products"
        constraints = [
            models.UniqueConstraint(
                fields=["name", "market"],
                name="products_unique_name_market",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.market})"

