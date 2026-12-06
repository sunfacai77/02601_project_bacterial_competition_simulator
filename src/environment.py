import math
from dataclasses import dataclass, field

from .bacterium import Bacterium, update_orientation, update_velocity, update_position, distance
from .datatypes import OrderedPair
from .divison import update_energy, update_divide_state, divide


DEFAULT_DEAD_CELL_CLEARANCE_TIME = 10.0  # Simulation seconds


@dataclass
class Environment:
    """
    # Author: Shengxuan
    A square surface containing the bacteria at a single time point.

    Attributes:
        width: Side length of the square, following Sky.width / Universe.width.
        bacteria: Living and dead agents in this snapshot.
        max_bacterium_speed: Speed limit, corresponding to max_boid_speed.
        proximity: Neighborhood distance for future movement rules, as in HW1.
        contact_distance: Separate threshold for bacterial contact and killing.
        dead_cell_clearance_time: Seconds a dead agent stays in the environment.

    Set actual simulation parameters during initialization; they are not biological units.
    """

    width: float = 0.0
    bacteria: list[Bacterium] = field(default_factory=list)
    max_bacterium_speed: float = 0.0
    proximity: float = 0.0
    contact_distance: float = 0.0
    mean_run_time: float = 0.0
    motility_speed: float = 0.0

    # * NEW ADDED: for dynamic clustering neighbor density check
    crowding_radius: float = 0.0
    crowding_threshold: int = 0
    crowded_speed_factor: float = 1.0  # when = 1.0 , no effect on speed

    # * NEW ADDED: for slow zone(4 circles) in the environment, bacteria will slow down when they enter the zone
    slow_zone_radius: float = 0.0
    slow_zone_min_factor: float = 0.4  # when = 1.0 , no effect on speed; 0.4 at the center

    dead_cell_clearance_time: float = DEFAULT_DEAD_CELL_CLEARANCE_TIME

    def __post_init__(self) -> None:
        if not 0 < self.dead_cell_clearance_time < math.inf:
            raise ValueError("Dead cell clearance time must be finite and positive.")

    def in_field(self, p: OrderedPair) -> bool:
        """
        Check [0, width] x [0, width], as in Universe.in_field.
        """

        if (0 <= p.x <= self.width) and (0 <= p.y <= self.width):
            return True
        else:
            return False

        # return (0 <= p.x <= self.width) and (0 <= p.y <= self.width)

    def slow_zone_centers(self) -> list[OrderedPair]:
        """
        # Author: Shengxuan
        Return 4 centers of slow zones, as in Universe.slow_zone_centers.
        """

        quarter = self.width / 4
        three_quarters = 3 * quarter

        return [
            OrderedPair(quarter, quarter),
            OrderedPair(three_quarters, quarter),
            OrderedPair(quarter, three_quarters),
            OrderedPair(three_quarters, three_quarters)
        ]

    def slow_zone_speed_factor(self, position: OrderedPair) -> float:
        """
        # Author: Shengxuan
        Return the speed factor for a bacterium at the given position.
        Based on the distance to the nearest slow zone center, the distance determines the speed factor(linear interpolation
        """
        radius = self.slow_zone_radius

        if radius <= 0:
            return 1.0  # No slow zone effect

        for center in self.slow_zone_centers():
            dist_to_center = distance(position, center)

            if dist_to_center <= radius:
                # Linear interpolation of speed factor based on distance to center
                fraction = dist_to_center / radius
                return self.slow_zone_min_factor + (1 - self.slow_zone_min_factor) * fraction

        return 1.0  # outside of the slow zone


def copy_environment(current_environment: Environment) -> Environment:
    """
    # Author: Shengxuan
    Return an independent copy, as in copy_sky/copy_universe.

    Copy every parameter and bacterium, including alive and bacteria_type.
    Allocate new OrderedPair objects for position, velocity, and acceleration.
    Mutating the copy must not change any previous time point.
    """
    # copy -> environment -> bacterium -> OrderedPair (3-layer DEEP COPY)

    new_environment = Environment(
        width=current_environment.width,
        max_bacterium_speed=current_environment.max_bacterium_speed,  # make a default list for bacteria
        proximity=current_environment.proximity,
        contact_distance=current_environment.contact_distance,
        mean_run_time=current_environment.mean_run_time,
        motility_speed=current_environment.motility_speed,

        crowding_radius=current_environment.crowding_radius,
        crowding_threshold=current_environment.crowding_threshold,
        crowded_speed_factor=current_environment.crowded_speed_factor,

        slow_zone_radius=current_environment.slow_zone_radius,
        slow_zone_min_factor=current_environment.slow_zone_min_factor,
        dead_cell_clearance_time=current_environment.dead_cell_clearance_time,
    )

    for bacterium in current_environment.bacteria:
        new_bacterium = Bacterium(
            position=OrderedPair(  # make a deep copy
                bacterium.position.x,  
                bacterium.position.y
            ),
            velocity=OrderedPair(
                bacterium.velocity.x,
                bacterium.velocity.y
            ),

            orientation=bacterium.orientation,
            bacteria_type=bacterium.bacteria_type,
            integrity=bacterium.integrity,
            alive=bacterium.alive,
            attack_cooldown_remaining=bacterium.attack_cooldown_remaining,

            energy=bacterium.energy,
            energy_recovery_rate=bacterium.energy_recovery_rate,

            growth_rate=bacterium.growth_rate,
            growth_stage=bacterium.growth_stage,
            growth_threshold=bacterium.growth_threshold,

            is_division=bacterium.is_division,
            division_time=bacterium.division_time,

            radius=bacterium.radius,
            time_since_death=bacterium.time_since_death,
        )

        new_environment.bacteria.append(new_bacterium)

    return new_environment



def count_neighbors(
        bacterium: Bacterium,
        environment: Environment,
        radius: float
) -> int:
    """
    Author: Shengxuan
    Count the number of LIVING neighbors within the specified radius.
    """
    neighbor_count = 0

    for other_bacterium in environment.bacteria:
        if other_bacterium is bacterium:
            continue  # skip self
        elif not other_bacterium.alive:
            continue  # skip dead bacteria

        elif distance(bacterium.position, other_bacterium.position) <= radius:
            neighbor_count += 1

    return neighbor_count

def count_dead_neighbors(
        bacterium: Bacterium,
        environment: Environment,
        radius: float
    ) -> int:
    """
    Author: Houle
    Count the dead neighbors still present within the specified radius.
    """
    neighbor_count = 0

    for other_bacterium in environment.bacteria:
        if other_bacterium is bacterium:
            continue             # skip self
        elif other_bacterium.alive:
            continue       # skip live bacteria

        elif distance(bacterium.position, other_bacterium.position) <= radius:
            neighbor_count += 1

    return neighbor_count


def update_environment(
        current_environment: Environment,
        time_step: float,
        rng=None,
) -> Environment:
    """
    Author:Shengxuan, Yunlu(dead cell clearance),Houle(energy and division update)
    Return the next snapshot, as in update_sky/update_universe.

    Copy the current environment first. For each living agent, preserve its old
    acceleration and velocity, compute acceleration from current_environment,
    then assign update_velocity and update_position results to the copied agent.
    After motion, clear expired dead agents before counting neighbors for
    division. Resolve killing last, so newly dead agents start with zero
    elapsed time in this snapshot. Never mutate current_environment.
    time_step is measured in seconds and must be finite and positive. Attack
    cooldowns advance once per step, including while dividing or out of contact.
    """
    if not 0 < time_step < math.inf:
        raise ValueError("Time step must be finite and positive.")

    from .interactions import detect_contacts, resolve_killing

    next_environment = copy_environment(current_environment)
    new_born = []  # new bacteria from division

    for index, bacterium in enumerate(next_environment.bacteria):
        if not bacterium.alive:
            continue

        bacterium.attack_cooldown_remaining = max(
            0.0, bacterium.attack_cooldown_remaining - time_step
        )
        # Avoid an extra step of waiting after e.g. fifty 0.1-second steps.
        if math.isclose(bacterium.attack_cooldown_remaining, 0.0, abs_tol=1e-12):
            bacterium.attack_cooldown_remaining = 0.0

        # Compute new orientation and velocity of 'i' based on current environment

        bacterium.orientation = update_orientation(
            bacterium,
            current_environment.mean_run_time,
            time_step,
            rng=rng,

        )
        
        #count neighbour based on the previous timeshot
        #update velocity according to aggregation level
        old_bacterium = current_environment.bacteria[index]
        neighbor_count = count_neighbors(old_bacterium, current_environment, current_environment.crowding_radius)

        effective_speed = current_environment.motility_speed

        zone_factor = current_environment.slow_zone_speed_factor(old_bacterium.position)
        effective_speed *= zone_factor

        if neighbor_count > current_environment.crowding_threshold:
            effective_speed *= current_environment.crowded_speed_factor

        bacterium.velocity = update_velocity(
            bacterium,
            effective_speed,
            current_environment.max_bacterium_speed,
        )

        bacterium.position = update_position(
            bacterium,
            current_environment.width,
            time_step,
        )

    # clear out dead cells that have remained for a certain amount of time
    clearance_time = next_environment.dead_cell_clearance_time
    next_environment.bacteria = [
        bacterium for bacterium in next_environment.bacteria
        if not bacterium.advance_death_timer(time_step, clearance_time)
    ]

    # update energy and division state
    for bacterium in next_environment.bacteria:
        if not bacterium.alive:
            continue

        num_competitor = count_neighbors(bacterium, next_environment, 2 * next_environment.contact_distance)
        update_energy(bacterium, time_step, num_competitor)

        dead_neighbors = count_dead_neighbors(bacterium, next_environment, next_environment.contact_distance)
        update_divide_state(bacterium, time_step, dead_neighbors)

        if bacterium.is_division and bacterium.division_time <= 0:
            new_born.append(divide(bacterium, next_environment.width))

    next_environment.bacteria.extend(new_born)  # add newly divided bacteria from this round
    # do not update them in this round, put outside of the loop

    # After all motion update is complete, detect contacts and resolve killing on the copy
    contacts = detect_contacts(next_environment)  # ! return a list of ContactPairs, a tuple of two bacteria
    resolve_killing(contacts)  # ! update integrity I and alive status

    return next_environment
