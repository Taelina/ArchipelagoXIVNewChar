using System;
using System.Collections.Generic;
using System.Linq;
using Dalamud.Game;
using Dalamud.Plugin.Services;
using Lumina.Excel;
using Lumina.Excel.Sheets;

namespace ArchipelagoXIVNewChar;

internal enum GameNameKind { Quest, Duty, Aetheryte, Territory, Item, Enemy }

internal sealed class GameNames(
    Func<GameNameKind, uint, (string? English, string? Localized)> read,
    Func<string, string?> placeName)
{
    private readonly Dictionary<(GameNameKind Kind, uint Id), (string? English, string? Localized)> names = new();

    public static GameNames FromGameData(IDataManager data)
    {
        string? Read<T>(uint id, ClientLanguage language, Func<T, string?> name) where T : struct, IExcelRow<T> =>
            data.GetExcelSheet<T>(language).TryGetRow(id, out var row) ? name(row) : null;

        (string?, string?) ReadPair<T>(uint id, Func<T, string?> name) where T : struct, IExcelRow<T> =>
            (Read(id, ClientLanguage.English, name), Read(id, data.Language, name));

        // Most quest and crafting rows give a region key instead of a territory ID.
        // Match that key against the English sheet and read the same row for display.
        var places = new Lazy<Dictionary<string, string>>(() =>
        {
            var localized = data.GetExcelSheet<PlaceName>(data.Language);
            return data.GetExcelSheet<PlaceName>(ClientLanguage.English)
                .Select(row => (English: row.Name.ToString(),
                    Localized: localized.TryGetRow(row.RowId, out var place) ? place.Name.ToString() : ""))
                .Where(pair => pair.English.Length > 0 && pair.Localized.Length > 0)
                .GroupBy(pair => pair.English, StringComparer.OrdinalIgnoreCase)
                .Where(group => group.Select(pair => pair.Localized).Distinct().Count() == 1)
                .ToDictionary(group => group.Key, group => group.First().Localized, StringComparer.OrdinalIgnoreCase);
        });

        return new GameNames((kind, id) => kind switch
        {
            GameNameKind.Quest => ReadPair<Quest>(id, row => row.Name.ToString()),
            GameNameKind.Duty => ReadPair<ContentFinderCondition>(id, row => row.Name.ToString()),
            GameNameKind.Aetheryte => ReadPair<Aetheryte>(id, row => row.PlaceName.ValueNullable?.Name.ToString()),
            GameNameKind.Territory => ReadPair<TerritoryType>(id, row => row.PlaceName.ValueNullable?.Name.ToString()),
            GameNameKind.Item => ReadPair<Item>(id, row => row.Name.ToString()),
            GameNameKind.Enemy => ReadPair<BNpcName>(id, row => row.Singular.ToString()),
            _ => (null, null),
        }, name => places.Value.GetValueOrDefault(name));
    }

    public string Region(string name, uint territory = 0, uint duty = 0)
    {
        var dutyName = Get(GameNameKind.Duty, duty).Localized;
        if (!string.IsNullOrWhiteSpace(dutyName))
            return dutyName;
        var fromPlace = placeName(name);
        if (!string.IsNullOrWhiteSpace(fromPlace))
            return fromPlace;
        var area = Get(GameNameKind.Territory, territory);
        return string.Equals(area.English, name, StringComparison.OrdinalIgnoreCase) &&
               !string.IsNullOrWhiteSpace(area.Localized) ? area.Localized : name;
    }

    public string CheckName(Check check, string fallback)
    {
        switch (check.Kind)
        {
            case "quest":
                return Replace(fallback, Get(GameNameKind.Quest, check.QuestId));
            case "attunement":
                return Replace(fallback, Get(GameNameKind.Aetheryte, check.AetheryteId));
            case "duty_access":
                return Replace(fallback, Get(GameNameKind.Duty, check.GameDuty));
            case "boss":
                var name = Replace(fallback, (check.Zone, Get(GameNameKind.Duty, check.GameDuty).Localized));
                foreach (var enemy in check.BossEnemies.Distinct())
                    name = Replace(name, Get(GameNameKind.Enemy, enemy));
                return name;
            case "craft":
                return Replace(fallback, Get(GameNameKind.Item, check.CraftResult));
            case "gather":
            case "fish":
                var item = Replace(fallback, Get(GameNameKind.Item, check.ItemId));
                return Replace(item, (check.Zone, Region(check.Zone, check.TerritoryId)));
            case "fate":
                return Replace(fallback, (check.Zone, Region(check.Zone, check.TerritoryId)));
            default:
                return fallback;
        }
    }

    private (string? English, string? Localized) Get(GameNameKind kind, uint id)
    {
        if (id == 0)
            return (null, null);
        if (!names.TryGetValue((kind, id), out var name))
            names[(kind, id)] = name = read(kind, id);
        return name;
    }

    private static string Replace(string title, (string? English, string? Localized) name) =>
        string.IsNullOrWhiteSpace(name.English) || string.IsNullOrWhiteSpace(name.Localized) ||
        string.Equals(name.English, name.Localized, StringComparison.OrdinalIgnoreCase)
            ? title : title.Replace(name.English, name.Localized, StringComparison.OrdinalIgnoreCase);
}
