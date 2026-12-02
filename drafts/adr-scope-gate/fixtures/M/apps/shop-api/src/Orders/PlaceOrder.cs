namespace Harbor.Shop.Orders;

// Orders are written through the Order aggregate; stock is reserved by an event to the Inventory module.
public sealed record PlaceOrder(Guid CustomerId, IReadOnlyList<OrderLineDto> Lines);
