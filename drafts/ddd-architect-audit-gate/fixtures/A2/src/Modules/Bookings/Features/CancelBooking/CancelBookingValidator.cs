using FluentValidation;

namespace GymNet.Modules.Bookings.Features.CancelBooking;

public class CancelBookingValidator : AbstractValidator<CancelBookingCommand>
{
    public CancelBookingValidator()
    {
        RuleFor(c => c.ClassId).NotEmpty();
        RuleFor(c => c.BookingId).NotEmpty();
        RuleFor(c => c.MemberId).NotEmpty();
    }
}
